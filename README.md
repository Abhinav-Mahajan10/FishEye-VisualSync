# FishEye-VisualSync: ray-based epipolar time-offset search for fisheye stereo

**New here? Start with the plain-words [OVERVIEW.md](OVERVIEW.md).**


Course project for 16-822 (Geometry-Based Methods in Vision): an extension of VisualSync
(Liu et al., NeurIPS 2025) to fisheye cameras. Proposal: `16_822_project_proposal.pdf`.

**Question.** Two calibrated fisheye cameras film the same moving person, and one video
starts a few frames later than the other. Can we recover that integer frame offset from
the epipolar constraint evaluated on bearing rays (ray-based), when the naive alternative
(the pinhole epipolar constraint applied to distorted pixels) does not model the lens?

**Short answer from this first run.**

1. The ray-based objective is implemented correctly. On UnrealEgo2 the zero-offset residual
   is 0.001 px (median) and at most 0.02 px. It recovers 100 % of injected offsets on both
   datasets.
2. **On the full clips the naive pinhole objective does *not* fail.** It also recovers
   100 % of injected offsets (99.1 % with all 87 UnrealEgo2 joints). Rectification does too.
   The pinhole objective is biased at the true offset: its cost there has a floor of
   1–4 px instead of about 0. But a one-frame shift moves the limbs by more than that floor,
   and the median over thousands of observations finds the minimum anyway. Adding 4 px of
   Gaussian noise to the tracks does not change this.
3. The methods separate only in harder regimes:
   - **Short snippets.** Aligning a 3–10 frame snippet against the other stream, the pinhole
     gets 81–93 % exact on UnrealEgo2; ray gets 100 %.
   - **Peripheral observations only** (more than 60° off-axis). These are exactly the
     observations a 120° rectified view mostly cannot keep. With 10-frame snippets and no
     noise, ray gets 69 % (UnrealEgo2) and 94 % (RW). Rectify gets 33 % and 34 %; pinhole
     gets 9 % and 25 %.
4. A 120° rectified view throws away **10.8 % of UnrealEgo2 correspondences** (21 % of hand
   observations, 35 % of head observations) and **8.3 % on RW** (14 % of hands, 75 % of head).
5. Caveat about the "real" data: **UnrealEgo-RW's 2D joints are not image measurements.**
   They are exact Scaramuzza projections of the motion-capture 3D joints (reprojection error
   2e-5 px). RW therefore tests real human motion and a real rig calibration, not real
   tracking noise.
6. **Stretch goal (CoTracker3 on real RW video, 3 sequences).** Here every method breaks:
   21–41 % exact recovery, with no method ahead of another. The tracks are the bottleneck.
   The hand and forearm tracks, which carry the timing signal, drift by 50–75 px median and
   slide onto other surfaces. With real tracks the choice of objective does not matter yet.
7. **Round 6: RTMW whole-body keypoints (body + hands) on real RW video.** On the stretch goal's
   39 trials, replacing the tracks with per-frame detections gives 95–100 % exact for every method
   (ray with Huber: 100 %). Over 12 sequences on 10-frame snippets, ray goes from 31 % (round 5,
   body joints only) to 65 %; on joints ≥ 60° off-axis ray gets 34 %, pinhole 19 %, rectify 18 %.
   See [ROUND6.md](ROUND6.md).

**Round 2 (stress tests and a harder dataset, Harmony4D): see [STRESS_TESTS.md](STRESS_TESTS.md).**

**Round 3 (CoTracker3 tracks on the Harmony4D rig): see [TRACKS_H4D.md](TRACKS_H4D.md).**

**Round 4 (per-frame keypoint detections instead of tracks, Harmony4D + UnrealEgo-RW video): see [DETECTIONS.md](DETECTIONS.md).**

**Round 5 (12 real head-mounted sequences, off-axis breakdown, the dataset authors' egocentric network): see [EGO_RW.md](EGO_RW.md).**

**Round 6 (round 5's detector with its hand keypoints kept, and detector-uncertainty weighting): see [ROUND6.md](ROUND6.md).**

The naive objective fails for observations more than about 45° off-axis, for short snippets,
and for wide-baseline facing GoPro pairs. Rectification fails beyond about 60–70° off-axis.
The ray objective holds up in all of these.

Why the pinhole baseline holds up here: this is a head-mounted rig. The baseline is 12 cm,
the two cameras are almost parallel (0–2.2° apart) and have almost identical intrinsics.
Corresponding points therefore land on nearly the same image row in both fisheye images, so
the pinhole constraint is only mildly wrong. A wide-baseline or rotated pair would be a much
harder test for it; see "Where to go next".

![cost vs offset](results/fig_cost_vs_offset.png)

*Cost vs candidate offset for one sequence per dataset (injected offset 5). Top: full search
range. Bottom: zoom around the true offset, log scale. All three methods have their minimum
at the true offset. The ray and rectify costs fall to about 0 there (1e-3 px on UnrealEgo2,
1e-5 px on RW); the pinhole cost stays at 0.5–3 px.*

![hard regimes](results/fig_hard_regimes.png)

*Extra diagnostic: exact-recovery rate when a 10-frame snippet is aligned against the whole
other stream. With all observations every method works. With only peripheral observations
the ray objective is clearly ahead.*

---

## What was done

### Data (annotations only, from https://unrealego.mpi-inf.mpg.de)

| | UnrealEgo2 (synthetic) | UnrealEgo-RW (real) |
|---|---|---|
| split used | test | test |
| downloaded | pose archives of 6 environments (ArchVis, JapaneseRestaurant, Lab, ModernChinese, ModularBuilding, SubwayTrain): 183 sequences | all 93 test sequences (one 66 MB archive) |
| evaluated | 25 sequences (`results/selected_ue2.json`), at most 5 per environment | 8 sequences from all 3 test subjects (`results/selected_rw.json`), at most 3 per subject |
| joints | 16 benchmark joints (plus an all-87-joints variant with fingers and face) | 16 benchmark joints |
| image | 1024 × 1024, shared intrinsics | 872 × 872, separate left/right intrinsics |

**Sequence selection** (`scripts/01_select.py`). Every epipolar plane contains the baseline,
so a joint moving along the baseline carries no timing signal. Sequences are therefore ranked
by how fast the hands, feet and toes rotate *around the baseline axis* (degrees per frame),
not by total motion. Sequences need at least 64 frames: the largest injected offset is ±12,
so clips are T − 24 frames long, and 64 leaves at least 40. Limb ends must be visible in at
least 60 % of frames. UnrealEgo2 test sequences are short (median 49 frames), so only 68 of
183 qualified.

### Camera model (`fisheye_sync/cameras.py`)

Both datasets ship two calibrations: OpenCV fisheye (Kannala–Brandt, K + 4 coefficients) and
Scaramuzza (OCamCalib polynomial). To find out which one the 2D joints were generated with,
I projected the provided camera-frame 3D joints with each model (gate G1):

| | Scaramuzza (our implementation) | OpenCV fisheye / KB |
|---|---|---|
| UnrealEgo2, median / max px | 1.8e-5 / 5.6e-5 | 0.89 / 2.6e4 |
| UnrealEgo-RW, median / max px | 1.6e-5 / 5.9e-5 | 1.9 / 7.9 |

So the **Scaramuzza model** is the true model, with these conventions:
- the OCam z axis points backwards (z_ocam = −Z_OpenCV), so θ = atan(−Z / ‖(X, Y)‖);
- ρ = polyW2C(θ), and [u, v] = A·(ρ·(X, Y)/‖(X, Y)‖) + (x_c, y_c) with A = [[c, d], [e, 1]];
- no x/y swap, and `image_center` is (u, v). This matches the dataset's note that
  `size` and `image_center` are stored as [width, height].

**Inverse.** The affine part is inverted in closed form. The polynomial is inverted exactly
by solving polyW2C(θ) = ρ with Newton's method, initialised from the provided polynomialC2W.
On its own the provided C2W polynomial is only approximate: it is off by about 4e-4° median,
1.6e-3° worst on RW. The exact inverse matches the provided 3D directions to 2–3e-6°
(gate G2). The unprojection Jacobian (needed by the tangent Sampson error) is computed by
central differences with h = 1e-3 px.

**Cropping.** The UnrealEgo2 paper mentions cropping image margins. The provided 2D joints
agree with the provided 1024 × 1024 calibration to 1e-5 px, so the calibration and the
annotations are consistent with each other. In other words, the provided intrinsics already
refer to the provided image frame. For UnrealEgo2 I could not check this against the RGB
itself, because no RGB was downloaded. For RW, see the stretch section.

**Visibility.** An observation counts only if it lies inside the sensor rectangle *and*
inside `imageCircleRadius`. About 27 % of UnrealEgo2 annotations fall outside that region
(some 2D joints have negative or >1024 coordinates); on RW only 0.2 % do. The lens reaches
the image circle at 78.7° off-axis, i.e. about a 157° FOV.

### Rig pose (`scripts/00_gates.py`, gate G3)

Convention: X_right = R·X_left + t (cm), E = [t]×R, constraint b_rᵀ E b_l = 0.

- **UnrealEgo2.** The calibration files contain no extrinsic. I fit the pose with Kabsch on
  the provided `camera_left_pts3d` and `camera_right_pts3d` of the 158 *non-selected* test
  sequences: R = I to within 1e-4°, t = (12.000, 0, 0) cm, residual ≤ 0.002 cm. This agrees
  with the per-frame camera poses stored in the JSON (identical rotations, baseline
  11.999–12.001 cm).
- **UnrealEgo-RW.** No extrinsic is provided, so I used the same Kabsch fit on the
  non-selected sequences. One thing looked off at first: within a sequence the fit is exact
  (residual 0.0000 cm), but different sequences give different poses, up to 1.8° apart.
  The transform turns out to be **constant per capture session** (date/subject: S1, S9, S11)
  and different between sessions: 2.25°, 0.45° and 1.76° rotation, |t| = 11.9–12.4 cm. Each
  session evidently has its own stereo calibration. The main RW results therefore use a
  **per-session pose**, fit on that session's held-out sequences (21–40 per session).
  As an extra condition, I also report one **pooled pose**, which is wrong by 1.0–1.8° per
  session and so acts as a realistic calibration error.

### Objectives (`fisheye_sync/geometry.py`, `fisheye_sync/methods.py`)

- **ray (ours).** Unproject each pixel to a unit bearing with the exact inverse. Score it
  with the tangent Sampson error (Terekhov & Larsson, ICCV 2023), in pixels:
  e = b_rᵀ E b_l / sqrt(‖M_lᵀ Eᵀ b_r‖² + ‖M_rᵀ E b_l‖²), where M is the 3 × 2 Jacobian of the
  unprojection at the observation. With a pinhole unprojection this reduces exactly to the
  classical Sampson error.
- **pinhole.** The classical Sampson error with F = K⁻ᵀ E K⁻¹, applied directly to the raw
  distorted pixels. K is the pinhole a user would read off the same Scaramuzza calibration:
  f = |a0| of polynomialC2W (516.8 px on UnrealEgo2, 276/279 px on RW), and the principal
  point is `image_center`.
- **rectify.** Map each observation through the exact model into one virtual perspective
  view per camera, then apply the classical Sampson error with F = K_v⁻ᵀ E K_v⁻¹. The view
  has the same optical axis as the fisheye, 120° horizontal and vertical FOV (68° to the
  corners), and is 1024 px square. Observations that fall outside are dropped. Rectifying
  exact 2D points through the exact model loses nothing for the points it keeps, so on
  clean data this method can only lose by dropping observations and by weighting them
  differently.

### Offset search (`fisheye_sync/search.py`, `scripts/02_offsets.py`)

Written from scratch; no VisualSync code was used.
- **Injected offset d:** both clips are T − 24 frames long. The left clip starts at frame 12
  and the right clip starts d frames later.
- **Search:** each candidate c ∈ [−15, 15] pairs left frame i with right frame i − c over
  the overlap. The score is a robust mean of |residual| over all (frame, joint) pairs
  visible in both views: the **median**, and a **Huber** mean with δ = 2 px. The estimate
  is the argmin.
- **Trials:** offsets {0, ±1, ±2, ±3, ±5, ±8, ±12} on every selected sequence, giving 325
  trials on UnrealEgo2 and 104 on RW per configuration.

---

## Results

### Sanity gates (`results/gates.md`)

| | UnrealEgo2 | UnrealEgo-RW (per-session pose) | UnrealEgo-RW (pooled pose) |
|---|---|---|---|
| ray, zero-offset \|res\| median / p99 / max (px) | 0.0012 / 0.0098 / 0.020 | 7e-6 / 3e-5 / 5e-5 | 1.0 / 4.6 / 6.3 |
| rectify (kept pairs) | 0.0012 / 0.023 / 0.076 | 1e-5 / 6e-5 / 2e-4 | 1.4 / 11.7 / 19.6 |
| pinhole | 3.96 / 50.1 / 91.0 | 1.38 / 25.2 / 72.8 | 1.38 / 20.9 / 69.0 |

Both gates pass. UnrealEgo2 is "well under a pixel" as required. RW is about 0 with the
correct per-session pose, and at most a few pixels (≤ 6.3 px) with one pooled pose.

### Offset recovery (`results/tables.md`; numbers are identical for the median and Huber costs unless noted)

| dataset / setting | trials | ray: exact, mean err | pinhole: exact, mean err | rectify: exact, mean err |
|---|---|---|---|---|
| UnrealEgo2, 16 joints | 325 | 100 %, 0.000 | 100 %, 0.000 | 100 %, 0.000 |
| UnrealEgo2, all 87 joints (median) | 325 | 100 %, 0.000 | **99.1 %, 0.009** | 100 %, 0.000 |
| UnrealEgo-RW, 16 joints, per-session pose | 104 | 100 %, 0.000 | 100 %, 0.000 | 100 %, 0.000 |
| UnrealEgo-RW, 16 joints, pooled pose | 104 | 100 %, 0.000 | 100 %, 0.000 | 100 %, 0.000 |

Median and mean error are 0 frames everywhere except the starred pinhole row.

**Margin**, measured as the cost at the nearest wrong offset divided by the cost at the true
offset (median over trials, worst trial in parentheses):

| dataset | ray | pinhole | rectify |
|---|---|---|---|
| UnrealEgo2, 16 joints | 3950× (1808×) | **2.5× (1.07×)** | 4070× (2196×) |
| UnrealEgo2, all joints | 4610× (1883×) | **2.1× (0.99×)**: these are the 3 misses | 4181× (1987×) |
| UnrealEgo-RW, per-session pose | 4e5× | 5.9× (1.85×) | 4e5× |
| UnrealEgo-RW, pooled pose | 2.6× (1.82×) | 4.3× (2.00×) | 2.9× (1.78×) |

The pinhole objective always works with the smallest margin, so it is the one that would
break first. With a 1–2° pose error (pooled pose), the pose error dominates and all three
objectives have similar margins.

### Observations discarded by rectification (`results/rectification_drops.md`, 120° view)

| joint type | UnrealEgo2 obs dropped | UnrealEgo-RW obs dropped |
|---|---|---|
| head | 35.5 % | 70.1 % |
| neck | 1.7 % | 0.8 % |
| shoulder | 4.5 % | 5.0 % |
| elbow | 16.0 % | 5.6 % |
| hand | 19.6 % | 12.1 % |
| hip | 1.0 % | 0.0 % |
| knee | 5.7 % | 0.0 % |
| foot | 8.0 % | 0.4 % |
| toe | 9.3 % | 0.8 % |
| **all observations / correspondences** | **10.1 % / 10.8 %** | **7.4 % / 8.3 %** |

The full table also covers 90° and 150° views and the all-87-joints set. A 90° view drops
30–34 % on UnrealEgo2; a 150° view drops under 1 %.

### Extras, beyond the original plan and labelled as such

- **Pixel noise** (`scripts/04_noise.py`): i.i.d. Gaussian noise with σ ∈ {0.5, 1, 2, 4} px
  added to the existing annotations, 3 seeds. All three methods stay at 100 % exact on full
  clips. This only perturbs the provided annotations; nothing is rendered.
- **Hard regimes** (`scripts/05_hard.py`, second figure): a 3, 5 or 10-frame snippet is
  aligned against the whole other stream, with offsets ±1, ±3, ±8 and 8 random starts per
  sequence. The full table is in `results/tables.md`.

---

## Things that looked off / caveats

1. **RW 2D joints are synthetic reprojections** of the mocap 3D joints (G1: 2e-5 px). The
   "real data" result is about real motion and a real calibration, not real 2D measurements.
2. **RW rig pose differs per capture session** (1–2°), and no extrinsic ships with the data.
   It is handled with a per-session Kabsch fit on held-out sequences; see G3.
3. **RW left/right raw video frame indices** (`ego_frame_left` − `ego_frame_right`) differ by
   −1, +1 or +5 depending on the session. The dataset has already paired the frames, and
   "zero offset" here means the dataset's own pairing.
4. **The provided OpenCV-fisheye calibration does not reproduce the annotations.** It is off
   by 0.9–1.9 px median, and catastrophically for UnrealEgo2 points far off-axis. Using it
   would add a systematic error.
5. **4 of about 2 M visible UnrealEgo2 observations are degenerate.** These joints lie almost
   exactly behind the camera (179° off-axis) and project onto the image centre. They cannot
   be detected from 2D alone, but none of them occur in the selected sequences.
6. **UnrealEgo2 test sequences are short** (median 49 frames), so only 68 of 183 downloaded
   sequences were long enough for ±12 injected offsets with a ±15 search.
7. **Frame rate is not documented** for either dataset, so errors are reported in frames.

## Where to go next (pivot options)

- The headline experiment as designed (full clips with ground-truth tracks) cannot
  discriminate on these datasets, because all methods are perfect. The discriminating regimes
  are **few observations** (short snippets) and **peripheral observations**. That is where
  the proposal's claim (ray geometry "retains useful observations that rectification
  discards") shows up clearly. Option: make those the main experiments.
- **Predicted tracks** (the stretch goal) currently fail for every objective, because the
  hand and forearm tracks are lost. Before predicted tracks can test the geometry, the tracks
  need to be better. Options: seed on the visible limb surface rather than at the mocap joint
  centre; use many dense tracks per limb with a matcher (as VisualSync does); or re-seed
  periodically.
- **A rig where the pinhole constraint is badly wrong**: wide baseline and rotated cameras.
  The proposal lists KITTI-360 (fisheye + perspective). Its two fisheyes face sideways and
  barely overlap, but a perspective/fisheye pair with moving traffic would be a harder test.
- **Sub-frame offsets**: real offsets are not integers, and the pinhole's 1–4 px bias would
  shift a continuous argmin.

## Stretch goal: CoTracker3 tracks on real UnrealEgo-RW video

**Setup.**
- **Sequences:** S1 `seq_3-0-9` (114 frames), S9 `seq_1-0-0` (258 frames) and S11
  `seq_1-1-13` (117 frames), one per test subject, all among the 8 sequences evaluated above.
- **Video:** the RGB was streamed from the 40 GB test archive and only these 3 sequences
  were kept (0.6 GB, `scripts/dl_rw_rgb.sh`). Images are 872 × 872 and named by the same
  frame index as the annotations, so the provided calibration applies to them directly.
- **Tracker:** CoTracker3 offline (`scaled_offline.pth`), on one GPU, using 10–18 GB and
  about 2–6 s per view (`scripts/08_cotracker.py`).
- **Seeding:** each view is seeded at the ground-truth joint pixels of the first frame of
  *its own* clip. The left view is seeded at frame 12; the right view at frame 12 + d for
  each injected offset d. This way the seeds do not leak the synchronisation. Joint
  identity gives the cross-view match.
- **Masking:** an observation is used only if CoTracker marks it visible and it lies inside
  the fisheye image.
- **Evaluation:** the same clips, offsets, candidates and costs as the main experiment
  (`scripts/09_stretch_eval.py`).

| robust cost | method | trials | exact | within ±1 | mean err (frames) |
|---|---|---|---|---|---|
| median | ray + tangent Sampson | 39 | 20.5 % | 28.2 % | 4.23 |
| median | pinhole on distorted pixels | 39 | 25.6 % | 35.9 % | 5.92 |
| median | rectify 120° | 39 | 20.5 % | 33.3 % | 5.95 |
| Huber (δ = 2 px) | ray + tangent Sampson | 39 | 38.5 % | 69.2 % | 1.92 |
| Huber (δ = 2 px) | pinhole on distorted pixels | 39 | 41.0 % | 71.8 % | 1.77 |
| Huber (δ = 2 px) | rectify 120° | 39 | 41.0 % | 69.2 % | 2.28 |
| median | ray + tangent Sampson, **RTMW whole-body (round 6)** | 39 | 94.9 % | 100 % | 0.05 |
| median | pinhole on distorted pixels, **RTMW whole-body (round 6)** | 39 | 94.9 % | 100 % | 0.05 |
| median | rectify 120°, **RTMW whole-body (round 6)** | 39 | 94.9 % | 100 % | 0.05 |
| Huber (δ = 2 px) | ray + tangent Sampson, **RTMW whole-body (round 6)** | 39 | **100 %** | 100 % | 0.00 |
| Huber (δ = 2 px) | pinhole on distorted pixels, **RTMW whole-body (round 6)** | 39 | 97.4 % | 100 % | 0.03 |
| Huber (δ = 2 px) | rectify 120°, **RTMW whole-body (round 6)** | 39 | 97.4 % | 100 % | 0.03 |

Per sequence with Huber (CoTracker3 rows): S9 92 % exact for all three methods, S1 15 %, S11 8–15 %. On
10-frame snippets every method is at chance (2–8 %).

*RTMW whole-body (round 6):* the same 39 trials with the RTMW detector's body and hand keypoints
(score ≥ 3) in place of the CoTracker3 tracks (`scripts/29_stretch_wholebody.py`,
`results/round6/stretch_wholebody.md`). Detected per frame, the keypoints do not drift, so the
stretch goal works; on full clips the three objectives are then nearly tied, and they separate on
short, off-axis snippets ([ROUND6.md](ROUND6.md)).

**Why it fails.**
- **Zero-offset residual.** With predicted tracks it is 3.8 px median and 28 px p90 for the
  ray method, compared with about 0 px for the ground-truth tracks.
- **Hands and forearms drift most:** 57 px median from the annotated joints (p90 259 px);
  elbows 48 px. Torso tracks are within about 20 px.
  `results/stretch/tracks_vs_gt_S9.jpg` shows the hand and forearm tracks sliding onto the
  face and glasses as the arms move.
- **Why the hands go first.** Hands move fastest, sit in the periphery, and are thin, so the
  seed often lands on the edge of the limb or on the background. Part of the distance above
  is by construction: the ground-truth 2D joint is the projected mocap joint centre, and it
  sits tens of pixels off the visible hand
  (`results/stretch/overlay_skel_left_f0.jpg`).
- **Consequence for the costs.** The torso joints are tracked well but barely move relative
  to the head-mounted cameras, so the median cost is dominated by torso tracking noise. The
  Huber cost uses more of the limb signal, which is why it is better here.

The full summary is in `results/stretch/summary.md`, and the per-trial data in
`results/stretch/*.csv`.

## Reproduce

```bash
# Python env with numpy, scipy, matplotlib, pandas (we used an existing conda env)
export OMP_NUM_THREADS=2
# data: see data/README_DATA.md (annotation archives are streamed, ~1.7 GB on disk)
cd scripts
python 01_select.py     # sequence selection -> results/selected_*.json
python 00_gates.py      # gates G1-G4 + rig pose -> results/gates.md, results/pose_*.json
python 02_offsets.py    # main experiment -> results/offsets_*.csv, curves_*.npz
python 03_drops.py      # rectification drops -> results/rectification_drops.md
python 04_noise.py      # extra: pixel noise
python 05_hard.py       # extra: short snippets / peripheral only
python 06_figures.py && python 07_tables.py
# stretch (needs RGB + CoTracker3; repo/ckpt paths at the top of 08_cotracker.py)
bash dl_rw_rgb.sh
CUDA_VISIBLE_DEVICES=<gpu> python 08_cotracker.py studio/2023_01_17/S1/seq_3-0-9 \
    studio/2023_08_23/S9/seq_1-0-0 studio/2023_08_25/S11/seq_1-1-13
python 09_stretch_eval.py
```

Runtime: everything except the stretch goal takes a few minutes on CPU, with no GPU. The
stretch goal needs one GPU for under a minute, plus the ~40 GB streamed download (about
40 minutes at 17 MB/s).

Layout: `fisheye_sync/` holds the library (camera models, residuals, methods, search).
`scripts/` holds the experiments. `results/` holds the tables, figures and CSVs. `data/`
holds the calibration and split files; the annotation archives are downloaded, not
committed.

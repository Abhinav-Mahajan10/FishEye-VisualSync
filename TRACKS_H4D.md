# Round 3: predicted tracks on the Harmony4D rig

Rounds 1 and 2 used projected ground-truth joints as correspondences. This round asks whether
the differences from round 2 survive when the correspondences come from a point tracker
(CoTracker3) on real video, on the wide-baseline GoPro rig where the pinhole objective already
failed with clean joints.

**Answer.** Partly.
- **Track error dominates.** It is 30–150 px median in 4K pixels. The one-frame timing signal
  is 1–3 px, so no objective recovers the exact offset reliably: 40–50 % exact over all pairs.
- **The pinhole objective is still worst.** Its mean error is 2.4 frames, against 1.0 for ray
  and rectify. The gap only shows clearly where the tracks are good enough (sword3: pinhole 65 %
  exact, ray 79 %, rectify 81 %).
- **Ray and rectify tie.** The people sit near the image centres on this rig, as in round 2.
- **The tracker is the bottleneck, not the camera model.** That holds for any real-video
  version of this project.

## Setup (`scripts/15_h4d_cotracker.py`, `16_h4d_track_eval.py`, `17_h4d_track_diag.py`)

- **Pairs.** 12 camera pairs: 4 per subsequence (01_hugging/002, 06_sword3/001,
  08_ballroom2/007), one per axis-angle bin (0–45°, 45–90°, 90–135°, 135–180°). The list is in
  `results/h4d_track_pairs.csv`.
- **Frames.** Frames 1–300 per camera (about 15 s), read out of the Hugging Face zips with
  HTTP range requests: 20 cameras, about 1 GB, kept under `data/raw/h4d`, not in git.
- **Tracker.** CoTracker3 offline (`scaled_offline.pth`), run at 960 × 540 (1/4 resolution).
  Tracks are stored in full-resolution pixels.
- **Seeding.** For each injected offset d, camera b is seeded at frame 12 + d and camera a at
  frame 12. Seeds are the 34 projected GT joints (2 people × COCO-17), so each clip starts from
  its own first frame as in the round 1 stretch.
- **Offsets.** 13 injected offsets (0, ±1, ±2, ±3, ±5, ±8, ±12). Search over ±15 with median
  and Huber costs, same clips as before.
- **Valid observations.** An observation is used if CoTracker3 marks it visible, it is inside
  the valid image field, and the GT confidence is > 0.
- **Control.** The same pairs and frames are also run with projected GT joints.
- **Compute.** One GPU (shared, 18 GB peak) for about 3 minutes in total, 2 CPU threads.

## Results (`results/stretch/h4d_track_summary.md`)

Exact / within ±1 frame, 12 pairs × 13 offsets = 156 trials per method and cost.

| correspondences | cost | ray | pinhole | rectify |
|---|---|---|---|---|
| projected GT joints | median | 100 % / 100 % | **94 %** / 100 % (77 % on facing pairs) | 100 % / 100 % |
| CoTracker3 | median | 50 % / 81 % | 40 % / 73 % | 48 % / 81 % |
| CoTracker3 | Huber | 47 % / 86 % | 38 % / 76 % | 44 % / 81 % |

Mean |error| with CoTracker3 and the median cost: ray 0.97, rectify 1.02, **pinhole 2.40**
frames. Pinhole makes the large mistakes.

By subsequence (CoTracker3, median cost, exact / ±1):

| subsequence | ray | pinhole | rectify | visible obs. | noise / signal |
|---|---|---|---|---|---|
| 06_sword3 | 79 % / 94 % | **65 %** / 83 % | 81 % / 94 % | 6–16 % | 0.6–1.0 |
| 01_hugging | 52 % / 94 % | 44 % / 100 % | 46 % / 92 % | 18–28 % | 2.8–8.6 |
| 08_ballroom2 | 19 % / 54 % | 12 % / 37 % | 17 % / 56 % | 3–9 % | 1.9–3.8 |

## Why the tracks limit everything (`results/stretch/h4d_track_diag.md`)

**Signal vs noise.** Per pair:
- **Signal:** the median ray residual that a one-frame offset produces on GT joints, 0.8–3.3 px.
- **Noise:** the median ray residual of the CoTracker3 tracks at the true offset, 1.5–12 px.

Only on sword3 is noise ≤ signal, and only there does the exact offset come out most of the
time. Ballroom2 has the smallest people in frame, the smallest signal (about 1 px) and the
fewest visible observations (3–9 %).

**Track distance from the projected GT joint (4K px, median / p90):**

| head | shoulder | elbow | hand | hip | knee | foot |
|---|---|---|---|---|---|---|
| 33 / 195 | 50 / 220 | 119 / 350 | 150 / 592 | 58 / 234 | 67 / 294 | 92 / 406 |

**Overlays** (green = projected GT joint, red = CoTracker3, hollow = marked occluded, yellow =
error). Seeding is correct: red sits on green at the seed frame. The failures build up over
time:
- **Hugging:** tracks jump to the other person or slide onto the torso when arms cross.
- **Ballroom:** the dancers are small and keep passing in front of each other, so tracks slide
  along the body.

![hugging](results/stretch/h4d_track_overlay_01_hugging.jpg)
![sword](results/stretch/h4d_track_overlay_06_sword3.jpg)
![ballroom](results/stretch/h4d_track_overlay_08_ballroom2.jpg)

## Caveats

- **Sample size.** 12 pairs from 3 subsequences, so 156 trials per cell. The 10-point gap
  between ray and pinhole overall is about 2 standard errors. The gap in mean error
  (0.97 vs 2.40 frames) is the more robust signal.
- **Rectify residuals are on a different scale.** Its virtual image has focal length 295 px,
  against about 1750 px for the GoPros. Compare where its cost minimum falls, not its residual
  size.
- **Joints vs. surface points.** The GT "joints" are skeleton joints inside the body. CoTracker3
  tracks a surface point near the seed, so part of the "track error" against the projected
  joint is a constant offset, not drift. It is still not a consistent 3D point across the two
  views, which is what the epipolar objective needs.
- **Not tested.** Matching tracks across views (seeding both views independently with a
  detector) is not tested. Seeding at GT joints is the optimistic case.

## What would help

- **Better correspondences:** fewer tracks lost to occlusion and identity swaps. Options are a
  2D keypoint detector run per frame (e.g. ViTPose), or CoTracker3 at higher resolution or
  re-seeded every N frames.
- **A visibility-aware robust cost.** It would need more visible observations than ballroom
  provides.

The geometric conclusion from rounds 1–2 stands: when the correspondences are good, the naive
objective is the one that fails.

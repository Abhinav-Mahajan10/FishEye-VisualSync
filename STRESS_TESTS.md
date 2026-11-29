# Round 2: where does the naive pinhole objective fail?

Round 1 (README) found that on full clips with annotated joints, all three objectives recover
every injected offset. This round looks for the regimes where the naive objective (pinhole
Sampson error on distorted pixels) breaks. Everything uses existing data only.

**Answer.** The naive objective fails in three ways:
1. **Off-axis observations.** Beyond about 45° off the optical axis, its error at the true
   offset is larger than the motion of one frame.
2. **Short clips.** With only a few frames, there are not enough observations to average
   that bias away.
3. **Wide-baseline facing cameras** (Harmony4D, a new dataset in this round).

The ray objective (ours) holds up in all three. Perspective rectification holds up until
the observations leave its field of view: it breaks beyond about 60–70° off-axis and
drops to 0 % beyond 70°.

## 1. Why the pinhole objective usually survives (`results/stress_bias.md`)

Columns:
- **pinhole bias:** median |pinhole residual| at the *true* pairing.
- **timing signal:** median |ray residual| when the right view is shifted by one frame.

The angle band is the larger of the two views' off-axis angles.

| band | UnrealEgo2 pinhole bias | UnrealEgo2 timing signal | RW pinhole bias | RW timing signal |
|---|---|---|---|---|
| 0–30° | 0.85 px | 5.6 px | 0.21 px | 3.0 px |
| 30–45° | 5.2 px | 5.2 px | 2.1 px | 3.3 px |
| 45–60° | 15.4 px | 4.5 px | 8.8 px | 3.4 px |
| 60–70° | 5.1 px | 1.2 px | 11.4 px | 3.0 px |
| 70–80° | 19.9 px | 4.1 px | 11.5 px | 7.3 px |

Near the image centre the bias is a fraction of the one-frame signal, and most observations
are near the centre. That lets the median ignore the periphery.

## 2. Failure map: snippet length × off-axis band (`scripts/10_stress.py`, clean annotations)

![failure map](results/fig_stress_failure_map.png)

Exact recovery as ray / pinhole / rectify. The left snippet is aligned against the whole
right stream, with offsets ±1, ±3, ±8 and 6 random starts per sequence. Only
correspondences inside the band are used. Full table: `results/stress.md`.

| UnrealEgo2 band | 5 frames | 10 frames | 20 frames | full clip |
|---|---|---|---|---|
| 0–30° | 90 / 83 / 90 | 97 / 92 / 97 | 98 / 94 / 98 | 100 / 100 / 100 |
| 30–45° | 95 / 61 / 95 | 97 / 70 / 97 | 98 / 83 / 98 | 100 / 96 / 100 |
| 45–60° | 100 / **33** / 100 | 100 / **44** / 100 | 100 / **56** / 100 | 100 / **72** / 100 |
| 60–70° | 70 / **12** / 54 | 81 / **17** / 64 | 90 / **17** / 80 | 100 / **32** / 96 |
| 70–80° | 64 / **11** / **0** | 68 / **14** / **0** | 72 / **26** / **0** | 92 / **32** / **0** |

| RW band | 5 frames | 10 frames | 20 frames | full clip |
|---|---|---|---|---|
| 45–60° | 100 / **25** / 100 | 100 / **29** / 100 | 100 / **56** / 100 | 100 / 100 / 100 |
| 60–70° | 96 / **19** / 71 | 100 / **24** / 98 | 100 / **32** / 100 | 100 / **48** / 100 |
| 70–80° | 33 / **0** / **0** | 54 / **15** / **0** | 73 / **35** / **0** | 88 / **50** / **0** |

Some cells fall short of 100 for the ray method even without noise. That happens when a
snippet has no correspondence in the band at all, which counts as a failure; the counts are
in `results/stress.md`.

## 3. Scarce signal: one joint type, 5- or 10-frame snippet (exact recovery)

| | ray | pinhole | rectify |
|---|---|---|---|
| UnrealEgo2 hands, 5 frames | 95 % | **53 %** | 81 % |
| UnrealEgo2 elbows, 5 frames | 100 % | **50 %** | 94 % |
| RW head, 10 frames | 100 % | **21 %** | **46 %** |
| RW elbows, 5 frames | 100 % | **62 %** | 100 % |

## 4. A harder rig: Harmony4D (`scripts/13_h4d.py`, `results/h4d.md`)

**Data.** Harmony4D (NeurIPS 2024, https://huggingface.co/datasets/Jyun-Ting/Harmony4D, MIT)
films two people with a ring of 20–22 static GoPros at 3840 × 2160. Each camera has its own
OPENCV_FISHEYE calibration (Kannala–Brandt k1..k4) and COLMAP extrinsics, and there are 3D
joints for both people (COCO-17).
- **Download:** annotations only, read straight out of the per-sequence zips with HTTP range
  requests (`scripts/remote_zip.py`, `scripts/h4d_fetch.py`). That is 228 MB for the 39 test
  subsequences, plus one frame per camera for visual checks.
- **Correspondences:** the 3D joints are projected through each calibration. This is the same
  construction as UnrealEgo's 2D joints, and the round trip is exact (1.5e-6°).
- **Coordinate convention:** taken from the authors' code. World is the `aria01` frame,
  mapped to COLMAP by `colmap_from_aria_transforms.pkl`.
- **Only 3 of 7 test sequences are usable.** For 03_grappling2 and 16_mma5 the transform file
  is missing. For 05_sword2 and 15_mma4 the provided transform puts the joints off the people
  (`results/stretch/h4d_check_sword2.jpg`). That leaves 11 subsequences from 01_hugging,
  06_sword3 and 08_ballroom2, all verified by overlay (`results/stretch/h4d_check_*.jpg`).
- **Pairs:** 132 camera pairs in 4 bins by the angle between optical axes, 33 per bin.
  Baselines run from 1.8 to 7 COLMAP units (about 1–4 m).

![harmony4d](results/fig_h4d.png)

| | ray | pinhole | rectify |
|---|---|---|---|
| zero-offset \|res\|, median (px) | 5e-14 | 1.4–2.0 | 1e-13 |
| full clips, facing pairs (135–180°), median cost | 100 % | **82.5 %** | 100 % |
| full clips, all pairs, median cost | 100 % | 95.6 % | 100 % |
| 3-frame snippets, clean | 100 % | **72 %** | 100 % |
| 10-frame snippets, clean | 100 % | **81 %** | 100 % |
| 10-frame snippets, σ = 3 px | 92 % | **72 %** | 92 % |

**What Harmony4D does not test.** The people stay near the image centres (median 13°
off-axis), so rectification keeps 100 % of observations. Here ray and rectify tie, and only
the pinhole is hurt. The separation between ray and rectification comes from the periphery,
which only the head-mounted UnrealEgo rigs exercise (section 2).

## 5. Sub-frame offsets: negative result (`results/stress.md`, S2)

I kept every k-th frame (k = 2, 3, 4) and started the right view r frames later, so the true
offset is r/k of a frame. A continuous search then interpolates the right-view tracks
linearly. All three objectives come out within 0.02–0.03 frames on average (p90 0.02–0.08).
Linear interpolation error dominates, and near-centre observations carry the pinhole. This
regime does not separate the methods.

## Summary: where each objective breaks

| regime | pinhole on distorted pixels | rectify to 120° | ray + tangent Sampson |
|---|---|---|---|
| full clips, mostly central observations | works | works | works |
| observations 45–60° off-axis | **fails** (17–72 % on UnrealEgo2) | works | works |
| observations 60–80° off-axis | **fails** | **fails** (0 % beyond 70°) | mostly works (50–100 %) |
| 3–10 frame snippets | **fails** (65–90 %) | works | works |
| wide-baseline facing cameras | **fails** (83 % on full clips) | works | works |
| real CoTracker3 tracks (round 1 stretch, UnrealEgo-RW) | fails | fails | fails |
| CoTracker3 tracks, Harmony4D ([round 3](TRACKS_H4D.md)) | 40 % exact, mean error 2.4 frames | 48 %, 1.0 frames | 50 %, 1.0 frames |
| RTMW detections, Harmony4D ([round 4](DETECTIONS.md)) | 71 % full / 21 % 10-frame | 74 % / 34 % | 77 % / 34 % |
| RTMW detections, head-mounted RW, 12 sequences ([round 5](EGO_RW.md)) | 77 % full / **13 %** 10-frame ≥ 60° | 83 % / **9 %** | 89 % / **23 %** (wins 11 of 12 sequences vs both) |
| RTMW + hand keypoints, head-mounted RW, 12 sequences ([round 6](ROUND6.md)) | 83 % full / **19 %** 10-frame ≥ 60° | 90 % / **18 %** | 90 % / **34 %** (wins 11 of 12 vs each, 1 loss vs rectify) |
| egocentric stereo network joints, head-mounted RW (round 5) | fails off-axis | fails off-axis | fails off-axis (the network couples the two views) |

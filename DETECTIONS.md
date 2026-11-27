# Round 4: per-frame keypoint detections instead of tracks

Round 3 showed that CoTracker3 tracks were the weak link on real video. They drift, swap onto
the other person, and sit 30–150 px from the joint (4K pixels), so no method recovered the
exact offset more than about half the time. This round replaces tracking with a per-frame
2D body-keypoint detector. Each frame is detected from scratch, so nothing drifts, and the
detector marks the same body joint in both cameras.

**Answer.**
- **Room-facing GoPros (Harmony4D): detections fix most of the problem.**
  - Full clips: ray 77 %, rectify 74 %, pinhole 71 % exact (round 3 tracks: 50 / 48 / 40 %).
  - Within ±1 frame, ray and rectify reach 100 % and pinhole 95 %.
  - Mean error is 0.23 frames for ray against 0.57 for pinhole.
  - On short snippets ray leads pinhole clearly: 34 % vs 21 % exact on 10 frames, 29 % vs
    18 % on 3 frames.
  - Ray and rectify still tie, because the people are near the image centres on this rig.
- **Head-mounted fisheye (UnrealEgo-RW): the off-the-shelf detector mostly fails.** Most of
  the wearer's body is detected 100–300 px off on an 872 px image, so most detections are
  thrown out by the confidence cut. Even rotating the image to the best angle, chosen with GT,
  leaves 36–237 px median error.
  - The detections that survive are mostly hands and elbows, at 16–18 px error.
  - On full clips those few points are enough for ray and rectify to get 100 % of the
    39 trials, against pinhole's 67 %.
  - Snippets fail for every method (12–25 %), because too few points survive.

**What this means.** With good correspondences, the round 2 picture comes back on real video:
the naive objective is the weakest of the three, most clearly on short snippets. The
remaining practical gap is detecting body joints in head-mounted fisheye images. That would
need a detector trained on egocentric fisheye data, which we have not tried.

## Setup (`scripts/18a_det_export.py`, `18b_detect.py`, `19_det_eval.py`, `20_det_overlay.py`)

- **Detector.** RTMW (RTMPose whole-body, "performance" mode, 384 × 288), via `rtmlib` +
  ONNX Runtime in the existing `rtm` conda env. The weights (316 MB) are in `data/models`.
  The env's own cuDNN 9 had to be put on `LD_LIBRARY_PATH` (`scripts/rtm_env.sh`).
- **Harmony4D.**
  - YOLOX finds person boxes in full-resolution 4K frames, then RTMW runs per box.
  - Detected people are labelled person 0 / 1 by matching to the projected GT skeletons.
    This uses GT for **identity only**, the optimistic counterpart of seeding CoTracker3 at GT
    joints. A wrong person or bystander that matches no skeleton is dropped.
  - Pairs: the same 12 camera pairs and 300 frames as round 3.
- **UnrealEgo-RW.**
  - The whole image is the person box, since the wearer is the only person.
  - Joint mapping: head = nose, neck = mean of the shoulders, then shoulders, elbows, wrists,
    hips, knees, ankles and big toes.
  - Sequences: the same 3 sequences with video as round 1's stretch (114 frames each).
- **Visibility.** A detection counts if its RTMW score is ≥ 3. On Harmony4D, scores ≥ 3 have
  a median error of 9–23 px; scores below 2 are mostly wrong. Thresholds 2 and 5 are checked
  below.
- **Search.** Same as before: 13 injected offsets, candidates ±15, median cost. Detections do
  not depend on the injected offset, so no per-offset seeding is needed.
- **Regimes.** Full clips (T − 24 frames), plus 3- and 10-frame left snippets against the
  whole right clip with 6 random starts per pair and offset (round 2 protocol). Every run is
  repeated with projected GT joints on the same frames.
- **Compute.** GPU 4, shared, about 1 GB, about 20 min in total for 6,684 frames; 2 CPU
  threads. Card 4 was agreed with the refiner session, which has priority on 0, 3 and 7.

## Results (`results/stretch/det_summary.md`; thresholds 2 and 5: `det_summary_thr2.md`, `_thr5.md`)

Exact / within ±1 frame, then mean |error| in frames. Harmony4D: 12 pairs × 13 offsets = 156
full-clip trials and 936 snippet trials per method. RW: 3 sequences × 13 = 39 full-clip trials
and 234 snippet trials.

| data | correspondences | regime | ray | pinhole | rectify |
|---|---|---|---|---|---|
| Harmony4D | CoTracker3 (round 3) | full | 50 / 81 %, 0.97 | 40 / 73 %, 2.40 | 48 / 81 %, 1.02 |
| Harmony4D | **RTMW detections** | full | **77 / 100 %, 0.23** | 71 / 95 %, 0.57 | 74 / 100 %, 0.26 |
| Harmony4D | RTMW detections | 10-frame snippet | **34 / 62 %** | 21 / 47 % | 34 / 63 % |
| Harmony4D | RTMW detections | 3-frame snippet | **29 / 55 %** | 18 / 40 % | 28 / 56 % |
| Harmony4D | projected GT | full | 100 % | 94 % | 100 % |
| Harmony4D | projected GT | 10-frame snippet | 100 % | **61 %** | 100 % |
| Harmony4D | projected GT | 3-frame snippet | 99 % | **48 %** | 99 % |
| RW | RTMW detections | full | **100 / 100 %, 0.00** | 67 / 100 %, 0.33 | 100 / 100 %, 0.00 |
| RW | RTMW detections | 10-frame snippet | 24 / 46 % | 25 / 43 % | 16 / 37 % |
| RW | projected GT | full / 10-frame | 100 % / 99 % | 100 % / 99 % | 100 % / 99 % |

By camera-axis angle (Harmony4D detections, full clips, exact):

| 0–45° | 45–90° | 90–135° | 135–180° |
|---|---|---|---|
| ray 67, pinhole 79, rectify 59 % | ray 100, pinhole **79**, rectify 100 % | ray 67, pinhole **33**, rectify 67 % | ray 74, pinhole 92, rectify 72 % |

With only 3 pairs per bin (39 trials), pinhole sometimes comes out ahead in a bin. The overall
numbers and the snippet rows are the reliable comparison.

**Threshold sensitivity** (exact, full clips, ray / pinhole / rectify):

| score ≥ | Harmony4D | RW |
|---|---|---|
| 2 | 75 / 65 / 75 % | 97 / 67 / 97 % |
| 3 (default) | 77 / 71 / 74 % | 100 / 67 / 100 % |
| 5 | 76 / **38** / 77 % | 44 / 46 / 41 % (only 329 joint pairs survive) |

Ray and rectify are stable at about 75 % on Harmony4D for every threshold, while pinhole
moves between 38 % and 71 %.

**Detector distance from the projected GT joint, kept detections (px, median / p90):**

| | head | shoulder | elbow | hand | hip | knee | foot |
|---|---|---|---|---|---|---|---|
| Harmony4D (4K) | 10 / 32 | 13 / 34 | 11 / 35 | 11 / 38 | 16 / 57 | 11 / 46 | 10 / 73 |
| CoTracker3, round 3 (4K) | 33 / 195 | 50 / 220 | 119 / 350 | 150 / 592 | 58 / 234 | 67 / 294 | 92 / 406 |
| RW (872 px) | 256* / 277 | 16 / 53 | 17 / 34 | 18 / 39 | 24 / 119 | 114 / 230 | 80 / 287 |

\* RW "head" is the detected nose against the motion-capture head joint inside the skull, so
that distance is a definition offset, not detector error.

## Overlays

Green = projected GT joint, red = detection (filled: kept, score ≥ 3; hollow: dropped),
yellow = error.

![hugging](results/stretch/det_overlay_h4d_hugging.jpg)
![sword](results/stretch/det_overlay_h4d_sword3.jpg)
![ballroom](results/stretch/det_overlay_h4d_ballroom2.jpg)

Head-mounted fisheye: most of the wearer's body is dropped or wrong. The kept points are
mainly hands.

![rw](results/stretch/det_overlay_rw_S9_left.jpg)

The same frames before any filtering, at three time points per view:
`results/stretch/det_overlay_rw_unfiltered.jpg`.

## Caveats

- **GT labels identities.** Labelling which detected person is which uses the GT skeletons.
  A real system would need cross-view person matching, for example by epipolar consistency.
- **RW is small.** 3 sequences, 39 full-clip trials, few surviving detections. The RW full-clip
  result (ray 100 % vs pinhole 67 %) is suggestive, not conclusive.
- **Ray and rectify tie on Harmony4D**, for the same reason as rounds 2 and 3: the people are
  near the image centres. The case that separates them, observations beyond 60–70° off-axis,
  is on head-mounted rigs, and there the detector is the bottleneck.

## Possible next steps

1. **An egocentric fisheye pose model** for the head-mounted rigs, e.g. one trained on
   UnrealEgo or EgoCap style data. This would test the regime where ray beats rectification
   on real video.
2. **Cross-view person matching** without GT, for Harmony4D, to remove the identity
   shortcut.
3. **More RW sequences with video** (step 3 of the plan, about 1–2 GB) to firm up the RW
   result. Worth it only together with (1).

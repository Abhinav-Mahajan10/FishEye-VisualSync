# Round 5: real head-mounted fisheye video (UnrealEgo-RW, 12 sequences)

Round 4 found that the off-the-shelf detector struggles on the head-mounted glasses rig, but
that test only had 3 sequences. This round uses 12 sequences (9 newly downloaded), tries the
dataset authors' own egocentric joint network, and splits the results by how far off-axis the
joints are, since off-axis is where the methods should differ.

**Answer.**
1. **Real video, real detections: ours is best where the theory says it should be.**
   - **Setup:** the off-the-shelf detector (RTMW), keeping only confident joints (mostly hands,
     which sit at the fisheye edge on this rig), on 10-frame snippets, using only joints more
     than 60° off-axis.
   - **Exact offset:** ray 23 %, pinhole 13 %, rectify 9 %.
   - **Consistency:** ray beats pinhole on **11 of 12 sequences with no losses**, and beats
     rectify on **11 of 12 with no losses**.
   - **Size of the gain, with 95 % intervals over sequences:** +10 points vs pinhole
     [+6, +14] and +14 points vs rectify [+8, +20].
   - **Full clips, all joints:** ray 89 %, pinhole 77 %, rectify 83 %.
2. **With perfect points (projected GT), the round 2 pattern holds on the real rig.**
   - **Full clips, joints ≥ 60° off-axis:** pinhole 56 %, against 100 % for ray and rectify.
   - **10-frame snippets, joints ≥ 60° off-axis:** ray 100 %, rectify 89 %, pinhole 22 %.
3. **The authors' egocentric network can't be used for synchronisation as it is.**
   - It is a **stereo** network: each view's joints depend on the other view's image.
   - Fed the true synchronised pair, it would leak the answer.
   - Fed the pair each candidate offset proposes, it makes the two views agree (about 1.5 px)
     at **every** offset, even 20 frames off. So agreement carries almost no timing
     information, and every method fails: 33–60 % exact on full clips. The network's own
     confidence does better (77 %), with no geometry at all.
   - Fed an unrelated partner frame (sync-free), its joints are noisy (median residual about
     10 px). All methods then manage full clips (100 %) but fail when restricted to off-axis
     joints, with no separation between them.

**What this means for the project.** The geometric claim holds on real head-mounted fisheye
video with real, single-view detections. The ray objective beats both the naive objective and
rectification on off-axis joints, consistently across sequences. The limit is the joint
detector:
- the generic detector gives few confident joints, so absolute numbers are low;
- the egocentric network that gives many accurate joints ties the two views together, which
  defeats the geometry.

A single-view egocentric fisheye joint detector would be the ideal input.

![round 5](results/fig_ego_rw.png)

Error bars: 95 % bootstrap over sequences, for each method on its own. The paired comparison
(per-sequence wins and losses, below) is tighter, because all methods see the same data.

## Data

- **12 UnrealEgo-RW test sequences with video:** the 3 from round 1's stretch goal plus 9 new
  ones. Top 3 per subject by limb-motion score, a superset of round 1's 8-sequence
  selection.
- **Frames:** 71–363 per sequence, 872 × 872 fisheye, per-session left→right pose.
- **Download:** the 40 GB test-video archive was streamed again and only these sequences kept
  (`scripts/dl_rw_rgb_more.sh`). That is 3.4 GB on disk in total, git-ignored.

## Joint sources (`scripts/18a_det_export.py`, `18b_detect.py`, `21_ego_heatmaps.py`, `21b_ego_hyp.py`)

| source | what it is | uses sync? |
|---|---|---|
| projected GT | the dataset's 2D joints (reprojected mocap) | – (ideal reference) |
| RTMW | off-the-shelf whole-body detector, whole image as the person box; kept if score ≥ 3 | no (single view, per frame) |
| ego, shuffle | Akada et al. CVPR 2024 stereo heatmap network; each view paired with a random frame of the other camera | no |
| ego, self | same network, each view paired with itself | no |
| ego, sync | same network on the true synchronised pair | **yes, reference only** |
| ego, hypothesis | network re-run for every candidate offset on the frame pairs it proposes | no (but see below) |

The ego network:
- **Weights:** the authors' released `best_net_HeatMap.pth` (`data/models/akada/`), loaded with
  `weights_only=True`.
- **Code:** their repo is cloned (not committed) with `git clone https://github.com/hiroyasuakada/3D-Human-Pose-Perception-from-Egocentric-Stereo-Videos third_party/akada_ue2` (commit 5d79459); helper module
  `fisheye_sync/ego_net.py`.
- **Variants:** pre-trained on UnrealEgo2 and fine-tuned on RW (`rw_ft`, the default), RW only
  (`rw_only`), and UnrealEgo2 only (`ue2`). All were trained on train splits; our sequences
  are test split.
- **Output:** 15 joints (no head) at 64 × 64, refined with a 5 × 5 soft-argmax; confidence is
  the heatmap peak, kept if ≥ 0.4.

**2D accuracy** (median px from the projected GT on 872 px images, kept observations):

| source | neck | shoulder | elbow | hand | hip | knee | foot | toe |
|---|---|---|---|---|---|---|---|---|
| ego rw_ft, sync (leaks) | 18 | 14 | 16 | 13 | 13 | 11 | 14 | 14 |
| ego rw_ft, shuffle | 22 | 24 | 36 | 22 | 22 | 19 | 24 | 23 |
| ego rw_ft, self | 21 | 18 | 16 | 16 | 22 | 15 | 17 | 16 |
| RTMW, score ≥ 3 | 84 | 18 | 18 | 16 | 28 | 61 | 51 | 97 |

## Results (`results/stretch/ego_summary.md`, `ego_hyp_summary.md`)

Exact offset recovery, ray / pinhole / rectify.
- **Trials:** 12 sequences × 13 injected offsets = 156 full-clip trials, and 936 snippet
  trials (6 random starts per sequence and offset).
- **Off-axis bands:** "≥ 60°" keeps only correspondences where the larger of the two views'
  angles from the optical axis is at least 60°. The angle comes from the observed point, not
  from GT.

| source | full, all | full, ≥ 60° | 10 frames, all | 10 frames, ≥ 45° | 10 frames, ≥ 60° |
|---|---|---|---|---|---|
| projected GT | 100 / 100 / 100 | 100 / **56** / 100 | 100 / 98 / 100 | 100 / **32** / 100 | 100 / **22** / 89 |
| **RTMW (real, sync-free)** | **89** / 77 / 83 | **61** / 42 / 45 | **32** / 23 / 25 | **25** / 19 / 20 | **23** / 13 / 9 |
| RTMW + hand keypoints (round 6, [ROUND6.md](ROUND6.md)) | **90** / 83 / 90 | **78** / 58 / 76 | **65** / 46 / 56 | **46** / 33 / 32 | **34** / 19 / 18 |
| ego shuffle (sync-free) | 100 / 100 / 100 | 8 / 10 / 8 | 61 / 59 / 59 | 5 / 4 / 7 | 4 / 6 / 3 |
| ego self (sync-free) | 74 / 77 / 71 | 24 / 36 / 32 | 35 / 38 / 35 | 9 / 11 / 7 | 7 / 7 / 3 |
| ego sync (**leaks**, reference) | 100 / 100 / 100 | 92 / **40** / 90 | 99 / 98 / 99 | 65 / **30** / 62 | 38 / **16** / 19 |
| ego hypothesis | 33 / 39 / 60 | 22 / 0 / 7 | 9 / 10 / 10 | 3 / 6 / 3 | 7 / 4 / 6 |

Confidence-only control for the hypothesis variant (no geometry): 77 % full, 42 % 10-frame.

**Paired comparison** (ray minus the other method, exact-recovery points averaged over
sequences, with a 95 % sequence bootstrap and per-sequence wins / losses):

| source, regime | ray − pinhole | ray − rectify |
|---|---|---|
| RTMW, 10 frames, ≥ 60° | **+9.6 [+5.6, +14.0], 11 / 0** | **+13.5 [+8.2, +19.9], 11 / 0** |
| RTMW, 10 frames, ≥ 45° | +6.2 [+0.4, +11.8], 9 / 3 | +4.4 [+1.2, +8.1], 9 / 2 |
| RTMW, 10 frames, all | +8.3 [+3.3, +13.1], 10 / 2 | +6.3 [+3.1, +9.8], 9 / 2 |
| RTMW, full, ≥ 60° | +19.2 [−16.7, +52.7], 4 / 2 | +16.0 [−8.3, +41.0], 4 / 1 |
| RTMW + hands (round 6), 10 frames, ≥ 60° | **+15.5 [+9.1, +22.6], 11 / 0** | **+15.9 [+9.9, +22.6], 11 / 1** |
| RTMW + hands (round 6), 10 frames, all | +19.0 [+7.7, +30.4], 10 / 2 | +9.6 [+3.8, +17.7], 10 / 2 |
| GT, 10 frames, ≥ 60° | +77.9 [+67.0, +87.5], 12 / 0 | +10.9 [+5.6, +19.3], 11 / 0 |
| GT, full, ≥ 60° | +43.6 [+17.9, +68.6], 7 / 0 | 0 |

**Detector threshold check** (RTMW score cut; 10 frames, ≥ 60°, exact ray / pinhole / rectify,
then ray's per-sequence wins / losses against each; `results/stretch/ego_summary_rtmw{2,5}_rtmw-gt.md`):

| score ≥ | ray / pinhole / rectify | vs pinhole | vs rectify |
|---|---|---|---|
| 2 | 20 / 12 / 7 % | 10 / 1 | 11 / 0 |
| 3 (default) | 23 / 13 / 9 % | 11 / 0 | 11 / 0 |
| 5 | 13 / 7 / 6 % | 8 / 3 | 10 / 1 |

The ordering ray > pinhole > rectify on off-axis snippets holds at every threshold. At 5, fewer
joints survive and all numbers drop.

## Why the stereo network defeats the geometry (`results/stretch/ego_hyp_summary.md`)

Below is the median ray residual of the hypothesis-conditioned joints, the same quantity for
projected GT joints, and the network's mean confidence, at a few frame shifts (sequence S1
seq_3-0-9):

| frame shift | 0 (true) | 1 | 3 | 8 | 20 |
|---|---|---|---|---|---|
| network joints, ray residual (px) | 1.5 | 1.5 | 1.7 | 1.8 | 2.1 |
| GT joints, ray residual (px) | 0.0 | 4.2 | 10.5 | 24.5 | 40.9 |
| network confidence | 0.53 | 0.51 | 0.49 | 0.47 | 0.43 |

The network learned the rig's geometry, and it moves both views' joints until they agree,
whichever frames it is given. Its joints are not two independent measurements, so an epipolar
objective cannot use them to tell time. This also explains why the `sync` reference is so
good, and why it must not be used. Mismatched inputs only show up as a small drop in
confidence.

## Caveats

- **Sample size.** 12 sequences from 3 subjects, one studio. The strongest result (RTMW
  snippets ≥ 60°) rests on the hands and forearms that RTMW detects confidently.
- **Correlated trials.** Snippets and offsets within a sequence are not independent. That is
  why the intervals resample whole sequences.
- **The `sync` row** shows what accurate joints would give: ray ≈ rectify > pinhole on full
  clips, and ray > both on 10-frame snippets beyond 60°. It is not a usable method.
- **Not tried:** a single-view egocentric fisheye 2D detector, and fine-tuning anything.
  Neither was available with released weights in the time we had.

# Round 6: use the hand keypoints, and test uncertainty weighting (head-mounted RW video)

Round 5's best real-video result used RTMW detections on 12 head-mounted UnrealEgo-RW sequences.
It used 16 body joints, gave every detection the same weight, and got ray 31 % exact on
10-frame snippets (23 % on joints >= 60° off-axis). This round asks two questions:

1. RTMW also outputs 42 hand keypoints, which round 5 discarded. Does using them help?
2. Does weighting each detection by the detector's own uncertainty help? This is a
   covariance-weighted (Mahalanobis) Sampson error, `fisheye_sync/weighted.py`.

**Answer.**
- **Hand keypoints: large gain, no tuning.** Same cost, same score cut (>= 3), same trials as
  round 5. On 10-frame snippets ray goes from 30.6 % to **65.3 %** exact, and wins on all
  12 / 12 sequences. Off-axis (>= 60°) it goes from 23.2 % to **34.1 %**. On 3-frame snippets
  it goes from 18.5 % to **38.9 %**.
- **Ray still beats the baselines when they get the same keypoints.** On 10-frame snippets
  >= 60° off-axis: ray 34.1 %, pinhole 18.6 %, rectify 18.2 %. Ray wins 11 / 0 sequences
  against pinhole and 11 / 1 against rectify.
- **Uncertainty weighting: negative result.** On the tuning split, the best weighted cost
  ties the plain costs (54.6 vs 54.3 selection score). On the test split it is slightly
  *worse* than the plain median (10-frame, all: 61.0 vs 65.3 %). The detector's spread (std
  of RTMW's SimCC distribution) predicts its actual error only weakly (rank correlation
  0.2–0.4 against GT on body joints) and is badly scaled (about 4 px predicted vs about 15 px
  actual). Weighting by it adds noise.

## Setup

- **Detections** (`scripts/25_det_full.py`): the same RTMW-x 384×288 model and the same
  whole-image box on the raw fisheye image as round 4/5. It now keeps all 133 keypoints, and
  for each one the std of the model's own per-axis distribution, softmax(10 · SimCC).
  - The score convention was checked: rtmlib's own score is the mean of the x/y peaks. With
    it, the kept counts per joint type match round 5 to within 0.3 %.
  - k16 = round 5's mapping. k65 = body + feet (COCO-WholeBody 0–22) + both hands (91–132).
    The face is left out: it is not in view of the downward glasses cameras.
  - Hand keypoints have no GT on RW, which doesn't matter: the cross-view correspondence is
    the keypoint identity.
- **Weighted cost** (`fisheye_sync/weighted.py`):
  e = f / sqrt(∇_l fᵀ Σ_l ∇_l f + ∇_r fᵀ Σ_r ∇_r f), with Σ = diag(σ_x², σ_y²) + s0² I.
  - It is implemented for all three objectives. For rectify, the gradient is chained through
    the rectification Jacobian, so Σ stays in fisheye pixels.
  - With Σ = I it reproduces tangent Sampson (ray) and Sampson (pinhole) exactly (checked:
    0 / 4e-15 px difference).
- **Protocol** (`scripts/26_eval_weighted.py`): identical to round 5. Same 12 sequences, 13
  offsets, ±15 candidates, full clips, and 3- and 10-frame snippets with **round 5's own
  snippet starts** (read from `results/stretch/ego_offsets.csv`), and the same off-axis bands.
  - Round 5's k16 configuration reproduces round 5 within about 1 point in nearly every cell
    (full ray 89.7 vs 89.1, 10-frame ray 30.6 vs 31.6, 10-frame >= 60° ray 23.2 vs 22.9).
    Pinhole on full clips differs by up to about 4 points.
- **Tuning without touching the test set:** 6 extra held-out RW test sequences, the next 2
  per subject by round 1's limb-motion ranking (`results/round6/sequences.json`).
  - The tuned settings are the score cut {2, 3}, the cost (median, or truncated least squares
    with scale / τ), and the floor s0.
  - Each method is tuned separately, so the baselines get the same help.
  - `scripts/27_report.py` writes `results/round6/summary.md`.

## Main table (12 test sequences, exact %; k65 = hand keypoints, round 5's cost, score >= 3)

| regime | band | round-5 ray (k16) | **k65 ray** | k65 pinhole | k65 rectify |
|---|---|---|---|---|---|
| full | all | 89.7 | **90.4** | 82.7 | 90.4 |
| full | >= 60° | 62.2 | **77.6** | 57.7 | 75.6 |
| 10 frames | all | 30.6 | **65.3** | 46.3 | 55.7 |
| 10 frames | >= 45° | 23.9 | **46.4** | 32.5 | 31.6 |
| 10 frames | >= 60° | 23.2 | **34.1** | 18.6 | 18.2 |
| 3 frames | all | 18.5 | **38.9** | 29.0 | 34.8 |
| 3 frames | >= 60° | 10.4 | **17.6** | 11.8 | 8.8 |

Paired per-sequence differences with 95 % sequence-bootstrap intervals and wins / losses:
`results/round6/paired_k65_orig.md`. Every snippet cell that compares k65 ray with round-5 ray
is positive with an interval excluding 0 (10 / 2 to 12 / 0 sequences). Full-clip cells are
not significant (only 13 trials per sequence).

## Caveats

- **Weighting, honestly.** On test, the cell-by-cell winner among the configurations is the
  unweighted one. We report it because it involves no tuned parameter (k65 + round 5's cost +
  round 5's cut), not because it won on test. The tuning split could not separate it from the
  weighted and truncated costs (all within 0.6 points).
- **Full-clip off-axis cells are noisy:** 156 trials, and the interval spans ±30 points.
- **The SimCC spread is not a calibrated uncertainty.** A detector trained to output
  calibrated per-keypoint covariances (or a calibration of σ against GT on held-out data)
  might make weighting useful. That is not tested here.
- **Same 3 subjects and one studio as round 5.**

## Reproduce

```bash
bash scripts/dl_rw_rgb_parallel.sh          # 32 GB in parallel range chunks (~6 min), extracts 18 sequences
CUDA_VISIBLE_DEVICES=0 TORCH_HOME=data/models/torch python scripts/25_det_full.py   # ~3 min
OMP_NUM_THREADS=1 python scripts/26_eval_weighted.py tune 18 && OMP_NUM_THREADS=1 python scripts/26_eval_weighted.py test 18  # ~2 min
python scripts/27_report.py
```
The env needs numpy, scipy, pandas, opencv, rtmlib and `onnxruntime-gpu[cuda,cudnn]`; no
conda CUDA paths are needed.

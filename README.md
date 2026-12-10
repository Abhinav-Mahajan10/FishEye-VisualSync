# FishEye-VisualSync

Course project for 16-822 (Geometry-Based Methods in Vision): VisualSync's epipolar offset search
(Liu et al., NeurIPS 2025) for fisheye cameras. The integer frame offset between two calibrated fisheye videos
is recovered by scanning candidate offsets and scoring the epipolar consistency of corresponding body joints.
Three epipolar errors are compared: the tangent Sampson error on rays unprojected with the exact lens model
(ours), the pinhole Sampson error on the raw distorted pixels, and the Sampson error after rectification to a
120° perspective view. Report: `report/main.pdf`; proposal: `16_822_project_proposal.pdf`; slides:
`FishEye-VisualSync_slides.pptx` (online: https://docs.google.com/presentation/d/1u2coKmNuO1cYXyvPv_XgDCQVhPzqU0wQktah0kybl7g).

```
fisheye_sync/   cameras.py (Scaramuzza, OpenCV fisheye), geometry.py, methods.py (the three errors),
                search.py (the search protocol), unrealego.py, harmony4d.py (data)
scripts/        downloads, prepare.py, the GPU front ends (detect, track, egonet, vggt_poses),
                the experiments (exact, real, calibration) and figures.py
results/        CSVs of every trial, numbers.md (every number in the report)
```

## Environments

- Analysis: Python 3.11 with numpy, scipy, pandas, matplotlib, pillow (`exact`, `real`, `calibration`,
  `figures`, `prepare`). The GPU scripts below need torch on top, except `detect.py`.
- RTMW (`detect.py`): `pip install rtmlib onnxruntime-gpu opencv-python scipy` and, for the cuDNN that pip
  installs,
  `export LD_LIBRARY_PATH=$(python -c 'import glob, nvidia; print(":".join(glob.glob(nvidia.__path__[0] + "/*/lib")))')`
  and `TORCH_HOME=data/models/torch` (where rtmlib keeps its weights).
- CoTracker3 (`track.py`): install https://github.com/facebookresearch/co-tracker and put `scaled_offline.pth`
  (https://huggingface.co/facebook/cotracker3) in `data/models/`.
- Stereo joint network (`egonet.py`): clone
  https://github.com/hiroyasuakada/3D-Human-Pose-Perception-from-Egocentric-Stereo-Videos into
  `third_party/akada_ue2` and put the authors' `rw_ft` weights at `data/models/akada/rw_ft/best_net_HeatMap.pth`.
- VGGT (`vggt_poses.py`): https://github.com/facebookresearch/vggt on `PYTHONPATH`; `VGGT_WEIGHTS` may point to
  a local copy of `facebook/VGGT-1B`.

## Reproduce

Downloads and caches go to `data/` (git-ignored, about 7 GB). `detect.py`, `track.py` and `egonet.py` cache
their outputs in `data/cache/` and skip what exists; `vggt_poses.py` always reruns. The CPU scripts use 16
processes.

```bash
bash scripts/download_unrealego.sh     # annotations, then streams the 40 GB RW video archive (~1 h)
python scripts/download_harmony4d.py   # range reads from Hugging Face, rate limited (~1 h)
python scripts/prepare.py              # sequences, rig poses, calibration checks (~1 min; 6 on a cold disk)
python scripts/detect.py               # RTMW keypoints, 24 RW views + 20 Harmony4D cameras (~25 min, GPU)
python scripts/track.py                # CoTracker3 tracks on the Harmony4D cameras (~15 min, GPU)
python scripts/egonet.py               # stereo joint network for every frame shift (GPU, ~8 min for 71 frames)
python scripts/vggt_poses.py           # VGGT relative poses (~20 min, GPU)
python scripts/exact.py                # exact correspondences (~2 min)
python scripts/real.py                 # detections and tracks (~1 min)
python scripts/calibration.py          # pose error, pixel noise and VGGT poses (~4 min)
python scripts/figures.py              # report/figures/*.pdf and results/numbers.md (~5 s)
```

`figures.py` needs only `results/` and the calibration files, so it reproduces every figure and number of the report from this repository alone, except the teaser, which draws UnrealEgo-RW frames.

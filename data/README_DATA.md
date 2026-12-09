# Data

Committed (Simplified BSD licence, MPI für Informatik, https://unrealego.mpi-inf.mpg.de):
- `calib/`: OpenCV-fisheye and Scaramuzza calibrations of UnrealEgo2 and UnrealEgo-RW.
- `UnrealEgoData2/`, `UnrealEgoData_rw/`: split lists.

Downloaded (git-ignored):
- `raw/ue2_test_pose/`, `raw/rw_test_pose/`, `raw/rw_test_rgb/`: `scripts/download_unrealego.sh`.
- `raw/h4d/`: Harmony4D test annotations and frames, `scripts/download_harmony4d.py`.
- `models/`: detector, tracker and network weights (see the README).
- `cache/`: annotation arrays, detections, tracks and network joints, written by the scripts.

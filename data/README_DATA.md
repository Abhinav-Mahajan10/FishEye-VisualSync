# Data

Small files committed here (Simplified BSD licence, MPI für Informatik, from https://unrealego.mpi-inf.mpg.de):
- `calib/`: OpenCV-fisheye and Scaramuzza calibration JSONs for UnrealEgo2 and UnrealEgo-RW.
- `UnrealEgoData2/`, `UnrealEgoData_rw/`: train/validation/test split lists.

Not committed (download with `scripts/download_data.sh`):
- `raw/ue2_test_pose/<env>/...`: UnrealEgo2 test pose annotations for 6 environments (~1.3 GB extracted).
- `raw/rw_test_pose/studio/...`: UnrealEgo-RW test pose annotations (~0.4 GB extracted).
- `raw/rw_test_rgb/...`: 3 RW test sequences of RGB for the CoTracker3 stretch goal
  (`scripts/dl_rw_rgb.sh` streams the ~40 GB archive and keeps only those sequences).
- `cache/`: per-sequence .npz caches built on first load.

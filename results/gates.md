# Sanity gates


## ue2  (183 test sequences on disk, 25 selected, 158 held out for the pose fit)

Visible observations (inside sensor and image circle): 1970455/2708310 (72.8 %). All gates below use visible observations only.

**G1 projection of provided 3D joints vs provided 2D joints** (px; median / p95 / p99 / max)

- Scaramuzza (our implementation): 1.849e-05 / 3.831e-05 / 4.416e-05 / 5.567e-05
- OpenCV fisheye / Kannala-Brandt (provided K, D): 0.8874 / 1.692 / 6.288 / 2.634e+04

**G2 unprojection vs provided 3D direction** (degrees; median / p95 / p99 / max)

- exact inverse (Newton on polynomialW2C): 2.415e-06 / 5.791e-06 / 8.954e-06 / 121.8
- provided polynomialC2W only: 0.0004443 / 0.0008826 / 0.001024 / 121.8

**G3 rig pose (X_right = R X_left + t, cm) from provided camera-frame 3D joints, fit on held-out (non-selected) sequences**

- pooled over all held-out sequences: rotation 0.0000 deg, t = [12.0, -0.0, 0.0] (|t| = 12.0000 cm), 1057659 points, residual cm median / p95 / max: 0.000664 / 0.001067 / 0.001836
- session `all` (158 held-out seqs): rotation 0.0000 deg (vs pooled 0.000 deg), t = [12.0, -0.0, 0.0], residual max 1.84e-03 cm; per-seq refits differ by <= 1.3e-04 deg, <= 4.8e-04 cm
- JSON camera poses: max |rot_left - rot_right| = 0.00e+00 deg; |trans_left - trans_right| = 11.9987..12.0013 cm

**G4 zero-offset residuals on the selected sequences** (|residual| px over visible pairs, 16 joints; median / p95 / p99 / max)

| method | kept pairs | \|res\| px |
|---|---|---|
| ray | 52548 | 0.001219 / 0.006143 / 0.009804 / 0.01966 |
| pinhole | 52548 | 3.964 / 35.82 / 50.09 / 90.98 |
| rectify | 46869 | 0.001156 / 0.009803 / 0.02289 / 0.07594 |


## rw  (93 test sequences on disk, 8 selected, 85 held out for the pose fit)

Visible observations (inside sensor and image circle): 766639/768384 (99.8 %). All gates below use visible observations only.

**G1 projection of provided 3D joints vs provided 2D joints** (px; median / p95 / p99 / max)

- Scaramuzza (our implementation): 1.645e-05 / 3.211e-05 / 4.078e-05 / 5.919e-05
- OpenCV fisheye / Kannala-Brandt (provided K, D): 1.917 / 2.48 / 2.561 / 7.896

**G2 unprojection vs provided 3D direction** (degrees; median / p95 / p99 / max)

- exact inverse (Newton on polynomialW2C): 3.195e-06 / 6.274e-06 / 7.918e-06 / 1.195e-05
- provided polynomialC2W only: 0.0003744 / 0.0008349 / 0.0009249 / 0.001578

**G3 rig pose (X_right = R X_left + t, cm) from provided camera-frame 3D joints, fit on held-out (non-selected) sequences**

- pooled over all held-out sequences: rotation 1.7125 deg, t = [11.9072, 0.0728, 0.5532] (|t| = 11.9203 cm), 354096 points, residual cm median / p95 / max: 1.115 / 3.231 / 4.817
- session `2023_01_17/S1` (40 held-out seqs): rotation 2.2467 deg (vs pooled 1.196 deg), t = [11.9526, 0.1722, 0.6112], residual max 2.59e-05 cm; per-seq refits differ by <= 2.4e-06 deg, <= 4.2e-07 cm
- session `2023_08_23/S9` (24 held-out seqs): rotation 0.4455 deg (vs pooled 1.774 deg), t = [12.1304, 0.0333, 0.4739], residual max 2.54e-05 cm; per-seq refits differ by <= 1.2e-06 deg, <= 3.8e-07 cm
- session `2023_08_25/S11` (21 held-out seqs): rotation 1.7623 deg (vs pooled 1.048 deg), t = [12.3579, -0.3547, 0.7076], residual max 2.43e-05 cm; per-seq refits differ by <= 0.0e+00 deg, <= 4.3e-07 cm

**G4 zero-offset residuals on the selected sequences** (|residual| px over visible pairs, 16 joints; median / p95 / p99 / max)

| method | kept pairs | \|res\| px |
|---|---|---|
| ray (session pose) | 30041 | 7.43e-06 / 2.211e-05 / 3.063e-05 / 5.44e-05 |
| pinhole (session pose) | 30041 | 1.379 / 18.06 / 25.15 / 72.83 |
| rectify (session pose) | 27538 | 1.074e-05 / 3.727e-05 / 5.969e-05 / 0.0001736 |
| ray (pooled pose) | 30041 | 1.008 / 3.437 / 4.585 / 6.261 |
| pinhole (pooled pose) | 30041 | 1.375 / 15.17 / 20.93 / 69.04 |
| rectify (pooled pose) | 27538 | 1.365 / 7.13 / 11.66 / 19.62 |

RW raw video frame index difference (ego_frame_left - ego_frame_right) over all test sequences: [-1, 1, 5]

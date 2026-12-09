# Calibration checks


## ue2: 183 test sequences, 68 eligible, 25 selected

- rig pose `all` from 158 held-out sequences: rotation 0.0000°, t = [12.0, -0.0, 0.0] cm, max residual 1.8e-03 cm
- provided 3D joints projected vs provided 2D joints (px, median / p99): Scaramuzza 1.8e-05 / 4.4e-05, OpenCV fisheye 0.74 / 3.9
- unprojection vs provided 3D direction (°, median / p99): exact inverse 2.3e-06 / 7.4e-06, provided C2W polynomial 0.00042 / 0.00096

## rw: 93 test sequences, 75 eligible, 12 selected

- rig pose `2023_01_17/S1` from 39 held-out sequences: rotation 2.2467°, t = [11.9526, 0.1722, 0.6112] cm, max residual 2.6e-05 cm
- rig pose `2023_08_23/S9` from 23 held-out sequences: rotation 0.4455°, t = [12.1304, 0.0333, 0.4739] cm, max residual 2.5e-05 cm
- rig pose `2023_08_25/S11` from 19 held-out sequences: rotation 1.7623°, t = [12.3579, -0.3547, 0.7076] cm, max residual 2.4e-05 cm
- provided 3D joints projected vs provided 2D joints (px, median / p99): Scaramuzza 1.6e-05 / 4.1e-05, OpenCV fisheye 1.9 / 2.6
- unprojection vs provided 3D direction (°, median / p99): exact inverse 3.2e-06 / 7.9e-06, provided C2W polynomial 0.00037 / 0.00092

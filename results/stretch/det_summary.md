# Per-frame RTMW keypoints vs projected GT joints (score threshold 3)

Exact / within ±1 frame, median cost. h4d = 12 Harmony4D pairs, rw = 3 UnrealEgo-RW sequences.

| dataset | source | regime | bin | ray | pinhole | rectify | mean err ray / pinhole / rectify |
|---|---|---|---|---|---|---|---|
| h4d | detector | full | 0-45 | 67 / 100 % | 79 / 100 % | 59 / 100 % | 0.33 / 0.21 / 0.41 |
| h4d | detector | full | 45-90 | 100 / 100 % | 79 / 79 % | 100 / 100 % | 0.00 / 1.33 / 0.00 |
| h4d | detector | full | 90-135 | 67 / 100 % | 33 / 100 % | 67 / 100 % | 0.33 / 0.67 / 0.33 |
| h4d | detector | full | 135-180 | 74 / 100 % | 92 / 100 % | 72 / 100 % | 0.26 / 0.08 / 0.28 |
| h4d | detector | full | all | 77 / 100 % | 71 / 95 % | 74 / 100 % | 0.23 / 0.57 / 0.26 |
| h4d | detector | snippet10 | 0-45 | 25 / 48 % | 13 / 42 % | 26 / 51 % | 3.85 / 5.40 / 3.71 |
| h4d | detector | snippet10 | 45-90 | 41 / 68 % | 24 / 37 % | 41 / 68 % | 2.29 / 5.47 / 2.38 |
| h4d | detector | snippet10 | 90-135 | 29 / 66 % | 17 / 59 % | 27 / 64 % | 2.66 / 3.31 / 2.65 |
| h4d | detector | snippet10 | 135-180 | 41 / 69 % | 29 / 49 % | 41 / 68 % | 3.12 / 3.93 / 3.14 |
| h4d | detector | snippet10 | all | 34 / 62 % | 21 / 47 % | 34 / 63 % | 2.98 / 4.53 / 2.97 |
| h4d | detector | snippet3 | 0-45 | 22 / 48 % | 14 / 38 % | 21 / 49 % | 3.87 / 5.38 / 3.79 |
| h4d | detector | snippet3 | 45-90 | 31 / 50 % | 15 / 30 % | 30 / 51 % | 3.52 / 6.12 / 3.56 |
| h4d | detector | snippet3 | 90-135 | 29 / 62 % | 21 / 47 % | 28 / 62 % | 2.85 / 3.78 / 2.87 |
| h4d | detector | snippet3 | 135-180 | 34 / 60 % | 23 / 45 % | 33 / 62 % | 3.09 / 3.69 / 3.05 |
| h4d | detector | snippet3 | all | 29 / 55 % | 18 / 40 % | 28 / 56 % | 3.33 / 4.74 / 3.32 |
| h4d | gt | full | 0-45 | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| h4d | gt | full | 45-90 | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| h4d | gt | full | 90-135 | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| h4d | gt | full | 135-180 | 100 / 100 % | 77 / 100 % | 100 / 100 % | 0.00 / 0.23 / 0.00 |
| h4d | gt | full | all | 100 / 100 % | 94 / 100 % | 100 / 100 % | 0.00 / 0.06 / 0.00 |
| h4d | gt | snippet10 | 0-45 | 100 / 100 % | 43 / 76 % | 100 / 100 % | 0.00 / 1.74 / 0.00 |
| h4d | gt | snippet10 | 45-90 | 100 / 100 % | 60 / 74 % | 100 / 100 % | 0.01 / 2.31 / 0.01 |
| h4d | gt | snippet10 | 90-135 | 100 / 100 % | 84 / 93 % | 100 / 100 % | 0.00 / 0.38 / 0.00 |
| h4d | gt | snippet10 | 135-180 | 100 / 100 % | 56 / 71 % | 100 / 100 % | 0.00 / 1.32 / 0.00 |
| h4d | gt | snippet10 | all | 100 / 100 % | 61 / 78 % | 100 / 100 % | 0.00 / 1.43 / 0.00 |
| h4d | gt | snippet3 | 0-45 | 99 / 99 % | 25 / 61 % | 99 / 99 % | 0.03 / 2.85 / 0.03 |
| h4d | gt | snippet3 | 45-90 | 98 / 99 % | 53 / 72 % | 98 / 99 % | 0.06 / 2.10 / 0.06 |
| h4d | gt | snippet3 | 90-135 | 99 / 99 % | 70 / 85 % | 99 / 99 % | 0.06 / 0.92 / 0.06 |
| h4d | gt | snippet3 | 135-180 | 99 / 99 % | 44 / 63 % | 99 / 99 % | 0.06 / 1.98 / 0.06 |
| h4d | gt | snippet3 | all | 99 / 99 % | 48 / 70 % | 99 / 99 % | 0.05 / 1.96 / 0.05 |
| rw | detector | full | all | 100 / 100 % | 67 / 100 % | 100 / 100 % | 0.00 / 0.33 / 0.00 |
| rw | detector | snippet10 | all | 24 / 46 % | 25 / 43 % | 16 / 37 % | 5.51 / 5.72 / 6.17 |
| rw | detector | snippet3 | all | 12 / 32 % | 17 / 34 % | 11 / 27 % | 7.04 / 7.41 / 7.25 |
| rw | gt | full | all | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| rw | gt | snippet10 | all | 99 / 99 % | 99 / 99 % | 99 / 99 % | 0.14 / 0.03 / 0.12 |
| rw | gt | snippet3 | all | 97 / 99 % | 95 / 98 % | 97 / 98 % | 0.16 / 0.19 / 0.26 |

## Zero-offset |residual| (px; median / p90)

- h4d detector pinhole: 8.33 / 36.4 (76303 pairs)
- h4d detector ray: 5.99 / 26.5 (76303 pairs)
- h4d detector rectify: 1.05 / 4.76 (76303 pairs)
- h4d gt pinhole: 2.81 / 15 (109033 pairs)
- h4d gt ray: 5.52e-14 / 1.62e-13 (109033 pairs)
- h4d gt rectify: 1.05e-13 / 4e-13 (109033 pairs)
- rw detector pinhole: 7.08 / 27.5 (1179 pairs)
- rw detector ray: 6.44 / 21.2 (1179 pairs)
- rw detector rectify: 8.52 / 27.8 (1042 pairs)
- rw gt pinhole: 1.04 / 14.9 (6642 pairs)
- rw gt ray: 7.37e-06 / 1.8e-05 (6642 pairs)
- rw gt rectify: 1.08e-05 / 2.88e-05 (6120 pairs)

## Detector distance from projected GT joints, kept detections (px; median / p90; n = detections kept)

- h4d head: 9.9 / 32.1  (n = 62733)
- h4d shoulder: 12.5 / 34.0  (n = 24040)
- h4d elbow: 11.3 / 35.3  (n = 21870)
- h4d hand: 10.5 / 38.3  (n = 19965)
- h4d hip: 16.2 / 56.7  (n = 23121)
- h4d knee: 11.4 / 46.4  (n = 23911)
- h4d foot: 9.9 / 73.3  (n = 22724)
- rw head: 255.8 / 277.3  (n = 746)
- rw neck: 66.7 / 89.7  (n = 59)
- rw shoulder: 15.9 / 53.2  (n = 490)
- rw elbow: 16.6 / 33.9  (n = 972)
- rw hand: 18.2 / 38.8  (n = 1121)
- rw hip: 24.3 / 118.5  (n = 306)
- rw knee: 114.2 / 230.3  (n = 261)
- rw foot: 79.6 / 287.2  (n = 235)
- rw toe: 100.3 / 329.1  (n = 280)
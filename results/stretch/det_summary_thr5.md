# Per-frame RTMW keypoints vs projected GT joints (score threshold 5)

Exact / within ±1 frame, median cost. h4d = 12 Harmony4D pairs, rw = 3 UnrealEgo-RW sequences.

| dataset | source | regime | bin | ray | pinhole | rectify | mean err ray / pinhole / rectify |
|---|---|---|---|---|---|---|---|
| h4d | detector | full | 0-45 | 67 / 100 % | 33 / 33 % | 67 / 100 % | 0.33 / 3.23 / 0.33 |
| h4d | detector | full | 45-90 | 72 / 100 % | 33 / 33 % | 74 / 100 % | 0.28 / 5.13 / 0.26 |
| h4d | detector | full | 90-135 | 67 / 100 % | 18 / 100 % | 67 / 100 % | 0.33 / 0.82 / 0.33 |
| h4d | detector | full | 135-180 | 100 / 100 % | 67 / 67 % | 100 / 100 % | 0.00 / 0.67 / 0.00 |
| h4d | detector | full | all | 76 / 100 % | 38 / 58 % | 77 / 100 % | 0.24 / 2.46 / 0.23 |
| h4d | detector | snippet10 | 0-45 | 25 / 44 % | 16 / 37 % | 25 / 43 % | 5.21 / 5.77 / 5.21 |
| h4d | detector | snippet10 | 45-90 | 33 / 60 % | 20 / 31 % | 33 / 59 % | 2.53 / 5.62 / 2.57 |
| h4d | detector | snippet10 | 90-135 | 19 / 59 % | 19 / 55 % | 19 / 59 % | 3.18 / 3.18 / 3.19 |
| h4d | detector | snippet10 | 135-180 | 38 / 64 % | 23 / 46 % | 37 / 63 % | 2.17 / 3.25 / 2.23 |
| h4d | detector | snippet10 | all | 29 / 57 % | 19 / 42 % | 28 / 56 % | 3.31 / 4.47 / 3.33 |
| h4d | detector | snippet3 | 0-45 | 19 / 37 % | 15 / 31 % | 21 / 36 % | 4.30 / 5.14 / 4.24 |
| h4d | detector | snippet3 | 45-90 | 18 / 38 % | 12 / 25 % | 18 / 36 % | 4.11 / 5.95 / 4.11 |
| h4d | detector | snippet3 | 90-135 | 20 / 50 % | 13 / 39 % | 20 / 50 % | 3.80 / 4.43 / 3.81 |
| h4d | detector | snippet3 | 135-180 | 24 / 52 % | 13 / 38 % | 24 / 52 % | 2.85 / 3.65 / 2.88 |
| h4d | detector | snippet3 | all | 20 / 44 % | 13 / 33 % | 21 / 43 % | 3.78 / 4.80 / 3.77 |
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
| rw | detector | full | all | 44 / 77 % | 46 / 69 % | 41 / 74 % | 3.33 / 2.38 / 3.15 |
| rw | detector | snippet10 | all | 18 / 43 % | 14 / 36 % | 12 / 38 % | 5.56 / 5.93 / 5.44 |
| rw | detector | snippet3 | all | 14 / 33 % | 7 / 26 % | 10 / 30 % | 5.74 / 6.02 / 5.09 |
| rw | gt | full | all | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| rw | gt | snippet10 | all | 99 / 99 % | 99 / 99 % | 99 / 99 % | 0.14 / 0.03 / 0.12 |
| rw | gt | snippet3 | all | 97 / 99 % | 95 / 98 % | 97 / 98 % | 0.16 / 0.19 / 0.26 |

## Zero-offset |residual| (px; median / p90)

- h4d detector pinhole: 6.62 / 27.4 (21046 pairs)
- h4d detector ray: 4.22 / 11.9 (21046 pairs)
- h4d detector rectify: 0.749 / 2.13 (21046 pairs)
- h4d gt pinhole: 2.81 / 15 (109033 pairs)
- h4d gt ray: 5.52e-14 / 1.62e-13 (109033 pairs)
- h4d gt rectify: 1.05e-13 / 4e-13 (109033 pairs)
- rw detector pinhole: 5.28 / 19.5 (329 pairs)
- rw detector ray: 4.37 / 9.04 (329 pairs)
- rw detector rectify: 5.32 / 12.1 (282 pairs)
- rw gt pinhole: 1.04 / 14.9 (6642 pairs)
- rw gt ray: 7.37e-06 / 1.8e-05 (6642 pairs)
- rw gt rectify: 1.08e-05 / 2.88e-05 (6120 pairs)

## Detector distance from projected GT joints, kept detections (px; median / p90; n = detections kept)

- h4d head: 8.7 / 20.1  (n = 37786)
- h4d shoulder: 9.8 / 23.8  (n = 5196)
- h4d elbow: 8.8 / 22.2  (n = 8597)
- h4d hand: 9.1 / 21.4  (n = 11517)
- h4d hip: 18.5 / 45.2  (n = 1385)
- h4d knee: 9.3 / 27.7  (n = 7698)
- h4d foot: 8.1 / 23.7  (n = 15468)
- rw head: 263.9 / 283.1  (n = 87)
- rw neck: none kept
- rw shoulder: 48.8 / 53.6  (n = 2)
- rw elbow: 15.6 / 28.3  (n = 323)
- rw hand: 15.8 / 28.3  (n = 673)
- rw hip: 13.7 / 16.1  (n = 28)
- rw knee: 12.7 / 166.5  (n = 37)
- rw foot: 12.1 / 283.7  (n = 33)
- rw toe: 22.6 / 44.1  (n = 24)
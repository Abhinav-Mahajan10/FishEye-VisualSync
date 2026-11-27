# Per-frame RTMW keypoints vs projected GT joints (score threshold 2)

Exact / within ±1 frame, median cost. h4d = 12 Harmony4D pairs, rw = 3 UnrealEgo-RW sequences.

| dataset | source | regime | bin | ray | pinhole | rectify | mean err ray / pinhole / rectify |
|---|---|---|---|---|---|---|---|
| h4d | detector | full | 0-45 | 67 / 100 % | 49 / 100 % | 67 / 100 % | 0.33 / 0.51 / 0.33 |
| h4d | detector | full | 45-90 | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| h4d | detector | full | 90-135 | 67 / 100 % | 46 / 100 % | 67 / 100 % | 0.33 / 0.54 / 0.33 |
| h4d | detector | full | 135-180 | 67 / 100 % | 67 / 67 % | 67 / 100 % | 0.33 / 0.67 / 0.33 |
| h4d | detector | full | all | 75 / 100 % | 65 / 92 % | 75 / 100 % | 0.25 / 0.43 / 0.25 |
| h4d | detector | snippet10 | 0-45 | 27 / 49 % | 12 / 39 % | 26 / 49 % | 3.65 / 5.58 / 3.56 |
| h4d | detector | snippet10 | 45-90 | 43 / 63 % | 26 / 39 % | 41 / 63 % | 2.64 / 5.49 / 2.59 |
| h4d | detector | snippet10 | 90-135 | 29 / 68 % | 19 / 56 % | 29 / 69 % | 2.44 / 2.99 / 2.33 |
| h4d | detector | snippet10 | 135-180 | 37 / 62 % | 27 / 49 % | 39 / 62 % | 3.40 / 3.90 / 3.43 |
| h4d | detector | snippet10 | all | 34 / 60 % | 21 / 46 % | 34 / 61 % | 3.03 / 4.49 / 2.98 |
| h4d | detector | snippet3 | 0-45 | 20 / 47 % | 15 / 36 % | 23 / 50 % | 3.85 / 5.30 / 3.68 |
| h4d | detector | snippet3 | 45-90 | 31 / 56 % | 16 / 33 % | 32 / 58 % | 3.33 / 5.72 / 3.35 |
| h4d | detector | snippet3 | 90-135 | 28 / 61 % | 23 / 48 % | 28 / 62 % | 2.84 / 3.41 / 2.80 |
| h4d | detector | snippet3 | 135-180 | 39 / 64 % | 23 / 47 % | 40 / 65 % | 3.24 / 3.74 / 3.09 |
| h4d | detector | snippet3 | all | 29 / 57 % | 19 / 41 % | 31 / 59 % | 3.32 / 4.54 / 3.23 |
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
| rw | detector | full | all | 97 / 100 % | 67 / 100 % | 97 / 100 % | 0.03 / 0.33 / 0.03 |
| rw | detector | snippet10 | all | 47 / 65 % | 37 / 58 % | 32 / 49 % | 3.49 / 4.57 / 4.80 |
| rw | detector | snippet3 | all | 15 / 28 % | 12 / 26 % | 13 / 24 % | 7.24 / 7.21 / 7.38 |
| rw | gt | full | all | 100 / 100 % | 100 / 100 % | 100 / 100 % | 0.00 / 0.00 / 0.00 |
| rw | gt | snippet10 | all | 99 / 99 % | 99 / 99 % | 99 / 99 % | 0.14 / 0.03 / 0.12 |
| rw | gt | snippet3 | all | 97 / 99 % | 95 / 98 % | 97 / 98 % | 0.16 / 0.19 / 0.26 |

## Zero-offset |residual| (px; median / p90)

- h4d detector pinhole: 9.26 / 46.8 (88908 pairs)
- h4d detector ray: 6.82 / 38.4 (88908 pairs)
- h4d detector rectify: 1.2 / 6.95 (88908 pairs)
- h4d gt pinhole: 2.81 / 15 (109033 pairs)
- h4d gt ray: 5.52e-14 / 1.62e-13 (109033 pairs)
- h4d gt rectify: 1.05e-13 / 4e-13 (109033 pairs)
- rw detector pinhole: 12.4 / 61.5 (3077 pairs)
- rw detector ray: 10.5 / 56.2 (3077 pairs)
- rw detector rectify: 13.7 / 73.8 (2732 pairs)
- rw gt pinhole: 1.04 / 14.9 (6642 pairs)
- rw gt ray: 7.37e-06 / 1.8e-05 (6642 pairs)
- rw gt rectify: 1.08e-05 / 2.88e-05 (6120 pairs)

## Detector distance from projected GT joints, kept detections (px; median / p90; n = detections kept)

- h4d head: 10.1 / 36.1  (n = 64558)
- h4d shoulder: 13.0 / 39.0  (n = 25815)
- h4d elbow: 12.9 / 70.4  (n = 25635)
- h4d hand: 12.8 / 102.2  (n = 25077)
- h4d hip: 17.4 / 67.5  (n = 25707)
- h4d knee: 12.2 / 69.0  (n = 25667)
- h4d foot: 10.9 / 151.4  (n = 24922)
- rw head: 249.8 / 276.4  (n = 973)
- rw neck: 69.4 / 100.9  (n = 505)
- rw shoulder: 23.1 / 79.6  (n = 1237)
- rw elbow: 17.9 / 49.6  (n = 1224)
- rw hand: 19.5 / 61.4  (n = 1340)
- rw hip: 42.4 / 135.9  (n = 1038)
- rw knee: 71.2 / 230.5  (n = 984)
- rw foot: 116.8 / 328.9  (n = 908)
- rw toe: 240.7 / 370.0  (n = 1209)
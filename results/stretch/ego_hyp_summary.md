# Hypothesis-conditioned egocentric joints, UnrealEgo-RW (12 sequences, network rw_ft)

Exact / within ±1 frame (mean |error|). Heatmap peak >= 0.4. `confidence` = no geometry, network agreement only.

| regime | off-axis band | ray | pinhole | rectify | confidence only | trials per method |
|---|---|---|---|---|---|---|
| full | all | 33 / 69 % (3.69) | 39 / 74 % (2.15) | 60 / 85 % (2.41) | 77 / 97 % (0.26) | 156 |
| full | >=45 | 17 / 24 % (8.74) | 15 / 16 % (7.65) | 12 / 19 % (9.10) | 33 / 67 % (2.76) | 156 |
| full | >=60 | 22 / 25 % (9.16) | 0 / 7 % (7.58) | 7 / 10 % (9.93) | 13 / 22 % (7.41) | 156 |
| snippet10 | all | 9 / 19 % (7.85) | 10 / 24 % (7.46) | 10 / 23 % (7.41) | 42 / 67 % (3.20) | 936 |
| snippet10 | >=45 | 3 / 8 % (9.96) | 6 / 12 % (8.97) | 3 / 9 % (9.72) | 8 / 18 % (8.44) | 936 |
| snippet10 | >=60 | 7 / 13 % (9.12) | 4 / 9 % (8.39) | 6 / 13 % (8.60) | 9 / 17 % (8.37) | 936 |
| snippet3 | all | 4 / 15 % (8.65) | 6 / 18 % (7.86) | 6 / 19 % (8.26) | 21 / 45 % (4.91) | 936 |
| snippet3 | >=45 | 2 / 9 % (9.88) | 4 / 11 % (8.86) | 3 / 9 % (9.79) | 4 / 13 % (8.59) | 936 |
| snippet3 | >=60 | 4 / 10 % (9.14) | 3 / 9 % (8.58) | 3 / 10 % (8.57) | 5 / 9 % (8.98) | 936 |

## Zero-offset |residual| at the true hypothesis (px; median / p90 / n)

- ray: 1.49 / 4.81 / 28788
- pinhole: 2.15 / 13.1 / 28788
- rectify: 1.88 / 7.97 / 27414

## Per sequence (full clips, all observations, exact %)

| sequence | ray | pinhole | rectify | confidence |
|---|---|---|---|---|
| studio/2023_01_17/S1/seq_1-1-0 | 0 | 0 | 0 | 100 |
| studio/2023_01_17/S1/seq_3-0-56 | 0 | 100 | 100 | 100 |
| studio/2023_01_17/S1/seq_3-0-9 | 77 | 0 | 0 | 100 |
| studio/2023_01_17/S1/seq_3-1-10 | 0 | 100 | 0 | 100 |
| studio/2023_08_23/S9/seq_1-0-0 | 0 | 100 | 100 | 100 |
| studio/2023_08_23/S9/seq_1-1-10 | 100 | 0 | 100 | 100 |
| studio/2023_08_23/S9/seq_1-1-7 | 15 | 8 | 15 | 100 |
| studio/2023_08_23/S9/seq_1-1-9 | 100 | 100 | 100 | 100 |
| studio/2023_08_25/S11/seq_1-1-11 | 0 | 62 | 100 | 0 |
| studio/2023_08_25/S11/seq_1-1-12 | 0 | 0 | 0 | 23 |
| studio/2023_08_25/S11/seq_1-1-13 | 8 | 0 | 100 | 0 |
| studio/2023_08_25/S11/seq_1-1-16 | 100 | 0 | 100 | 100 |
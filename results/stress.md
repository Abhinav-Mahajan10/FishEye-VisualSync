# Stress tests: where the naive pinhole objective fails


## S1 failure map, ue2: exact recovery (ray / pinhole / rectify), clean GT joints

Rows: off-axis band of the correspondences used (max of the two views). Columns: snippet length in frames ('full' = whole clip). Trials with no usable observation count as failures; the share of such trials is in brackets when > 0.

| band | 2 | 3 | 5 | 10 | 20 | 40 | full |
|---|---|---|---|---|---|---|---|
| 0-30° | 93 / 80 / 93 [7] | 95 / 85 / 95 [4] | 90 / 83 / 90 [9] | 97 / 92 / 97 [3] | 98 / 94 / 98 [2] | 100 / 100 / 100 | 100 / 100 / 100 |
| 30-45° | 94 / 51 / 94 [4] | 96 / 57 / 96 [3] | 95 / 61 / 95 [3] | 97 / 70 / 97 [2] | 98 / 83 / 98 | 100 / 88 / 100 | 100 / 96 / 100 |
| 45-60° | 98 / 17 / 98 | 99 / 26 / 99 | 100 / 33 / 100 | 100 / 44 / 100 | 100 / 56 / 100 | 100 / 56 / 100 | 100 / 72 / 100 |
| 60-70° | 60 / 8 / 37 [4] | 64 / 15 / 46 [4] | 70 / 12 / 54 [3] | 81 / 17 / 64 [3] | 90 / 17 / 80 [3] | 97 / 21 / 94 [3] | 100 / 32 / 96 |
| 70-80° | 50 / 8 / 0 [25] | 51 / 12 / 0 [26] | 64 / 11 / 0 [21] | 68 / 14 / 0 [20] | 72 / 26 / 0 [20] | 82 / 24 / 0 [11] | 92 / 32 / 0 [8] |
| all | 100 / 82 / 100 | 100 / 85 / 100 | 100 / 88 / 100 | 100 / 93 / 100 | 100 / 96 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |

## S1 failure map, rw: exact recovery (ray / pinhole / rectify), clean GT joints

Rows: off-axis band of the correspondences used (max of the two views). Columns: snippet length in frames ('full' = whole clip). Trials with no usable observation count as failures; the share of such trials is in brackets when > 0.

| band | 2 | 3 | 5 | 10 | 20 | 40 | full |
|---|---|---|---|---|---|---|---|
| 0-30° | 100 / 100 / 100 | 100 / 92 / 100 | 100 / 98 / 100 | 100 / 100 / 100 | 100 / 95 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| 30-45° | 96 / 63 / 96 | 96 / 52 / 96 | 98 / 82 / 98 | 98 / 85 / 98 | 100 / 96 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |
| 45-60° | 100 / 11 / 100 | 100 / 23 / 100 | 100 / 25 / 100 | 100 / 29 / 100 | 100 / 56 / 100 | 100 / 81 / 100 | 100 / 100 / 100 |
| 60-70° | 88 / 7 / 58 | 100 / 15 / 73 | 96 / 19 / 71 | 100 / 24 / 98 | 100 / 32 / 100 | 100 / 38 / 100 | 100 / 48 / 100 |
| 70-80° | 21 / 4 / 0 [36] | 19 / 3 / 0 [35] | 33 / 0 / 0 [33] | 54 / 15 / 0 [25] | 73 / 35 / 0 [21] | 71 / 33 / 0 [24] | 88 / 50 / 0 [12] |
| all | 100 / 94 / 100 | 100 / 94 / 100 | 100 / 94 / 100 | 100 / 98 / 100 | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 100 / 100 |

## S2 sub-frame offsets (every k-th frame, right starts r frames later -> true offset r/k)

Continuous search with linear interpolation of the right-view tracks. Error in (subsampled) frames.

| dataset | k | method | mean \|err\| | median \|err\| | p90 \|err\| | within 0.1 frame | rounds to correct nearest frame |
|---|---|---|---|---|---|---|---|
| rw | 2 | pinhole | 0.007 | 0.000 | 0.020 | 100 % | 50 % |
| rw | 2 | ray | 0.005 | 0.000 | 0.020 | 100 % | 50 % |
| rw | 2 | rectify | 0.006 | 0.000 | 0.020 | 100 % | 56 % |
| rw | 3 | pinhole | 0.018 | 0.017 | 0.033 | 100 % | 100 % |
| rw | 3 | ray | 0.021 | 0.013 | 0.053 | 96 % | 100 % |
| rw | 3 | rectify | 0.015 | 0.010 | 0.033 | 100 % | 100 % |
| rw | 4 | pinhole | 0.027 | 0.020 | 0.060 | 100 % | 88 % |
| rw | 4 | ray | 0.024 | 0.010 | 0.059 | 97 % | 84 % |
| rw | 4 | rectify | 0.023 | 0.015 | 0.050 | 100 % | 88 % |
| ue2 | 2 | pinhole | 0.025 | 0.020 | 0.042 | 94 % | 68 % |
| ue2 | 2 | ray | 0.009 | 0.000 | 0.022 | 100 % | 60 % |
| ue2 | 2 | rectify | 0.006 | 0.000 | 0.020 | 100 % | 62 % |
| ue2 | 3 | pinhole | 0.027 | 0.013 | 0.068 | 93 % | 100 % |
| ue2 | 3 | ray | 0.021 | 0.013 | 0.053 | 100 % | 100 % |
| ue2 | 3 | rectify | 0.016 | 0.013 | 0.047 | 100 % | 100 % |
| ue2 | 4 | pinhole | 0.029 | 0.020 | 0.060 | 97 % | 88 % |
| ue2 | 4 | ray | 0.033 | 0.020 | 0.070 | 93 % | 83 % |
| ue2 | 4 | rectify | 0.032 | 0.020 | 0.079 | 94 % | 83 % |

## S3 scarce signal: a single joint type, short snippet (exact recovery)

| dataset | joint | N | ray | pinhole | rectify |
|---|---|---|---|---|---|
| rw | elbow | 5 | 100 % | 62 % | 100 % |
| rw | elbow | 10 | 100 % | 80 % | 100 % |
| rw | foot | 5 | 100 % | 98 % | 100 % |
| rw | foot | 10 | 100 % | 100 % | 100 % |
| rw | hand | 5 | 100 % | 72 % | 94 % |
| rw | hand | 10 | 100 % | 92 % | 100 % |
| rw | head | 5 | 100 % | 15 % | 42 % |
| rw | head | 10 | 100 % | 21 % | 46 % |
| ue2 | elbow | 5 | 100 % | 50 % | 94 % |
| ue2 | elbow | 10 | 100 % | 52 % | 100 % |
| ue2 | foot | 5 | 100 % | 79 % | 96 % |
| ue2 | foot | 10 | 100 % | 90 % | 99 % |
| ue2 | hand | 5 | 95 % | 53 % | 81 % |
| ue2 | hand | 10 | 98 % | 60 % | 87 % |
| ue2 | head | 5 | 13 % | 1 % | 9 % |
| ue2 | head | 10 | 18 % | 2 % | 12 % |


bias = median |pinhole residual| at the true pairing; signal = median |ray residual| with a one-frame shift; also the pinhole residual with a one-frame shift.

| dataset | band (max of both views) | pairs | pinhole bias (px) | ray @ truth (px) | ray @ ±1 frame (px) | pinhole @ ±1 frame (px) | signal / bias |
|---|---|---|---|---|---|---|---|
| ue2 | 0-30° | 16539 | 0.85 | 0.0010 | 5.61 | 5.83 | 6.6 |
| ue2 | 30-45° | 13686 | 5.17 | 0.0013 | 5.15 | 8.97 | 1.0 |
| ue2 | 45-60° | 13066 | 15.44 | 0.0016 | 4.49 | 18.25 | 0.3 |
| ue2 | 60-70° | 6595 | 5.10 | 0.0015 | 1.18 | 5.30 | 0.2 |
| ue2 | 70-80° | 1873 | 19.93 | 0.0007 | 4.11 | 20.36 | 0.2 |
| rw | 0-30° | 12717 | 0.21 | 0.0000 | 2.98 | 3.02 | 14.3 |
| rw | 30-45° | 6915 | 2.08 | 0.0000 | 3.29 | 4.09 | 1.6 |
| rw | 45-60° | 6408 | 8.84 | 0.0000 | 3.42 | 9.96 | 0.4 |
| rw | 60-70° | 3253 | 11.36 | 0.0000 | 2.95 | 12.05 | 0.3 |
| rw | 70-80° | 405 | 11.49 | 0.0000 | 7.29 | 14.32 | 0.6 |
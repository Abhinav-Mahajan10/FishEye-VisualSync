# Round 6: whole-body keypoints + covariance-weighted Sampson (head-mounted RW video)

Configuration per row and method chosen on the 6 tuning sequences only (selection score = mean exact over the 9 regime x band cells); numbers are on the 12 round-5 test sequences with round 5's snippet starts. Exact / within ±1 %.


## full

| configuration | band | ray | pinhole | rectify |
|---|---|---|---|---|
| round 5 (k16, score>=3, own residual, median) | all | 89.7 / 100 | 80.8 / 100 | 82.7 / 98 |
| round 5 (k16, score>=3, own residual, median) | >=45 | 74.4 / 93 | 71.8 / 87 | 74.4 / 84 |
| round 5 (k16, score>=3, own residual, median) | >=60 | 62.2 / 96 | 42.9 / 79 | 44.9 / 74 |
| + hand keypoints (k65, own residual, median) | all | 90.4 / 100 | 78.2 / 100 | 91.0 / 100 |
| + hand keypoints (k65, own residual, median) | >=45 | 80.1 / 100 | 84.0 / 99 | 73.7 / 100 |
| + hand keypoints (k65, own residual, median) | >=60 | 77.6 / 99 | 64.7 / 85 | 83.3 / 89 |
| + weighting only (k16, weighted cost) | all | 82.7 / 100 | 80.1 / 100 | 75.0 / 100 |
| + weighting only (k16, weighted cost) | >=45 | 75.0 / 95 | 75.0 / 98 | 80.1 / 100 |
| + weighting only (k16, weighted cost) | >=60 | 66.7 / 95 | 61.5 / 90 | 40.4 / 79 |
| + hand keypoints + uniform robust cost (k65, u_*) | all | 79.5 / 100 | 78.2 / 100 | 90.4 / 100 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=45 | 73.1 / 100 | 84.0 / 99 | 74.4 / 99 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=60 | 80.8 / 97 | 64.7 / 85 | 66.7 / 83 |
| A: hand keypoints + weighting (k65, weighted cost) | all | 76.9 / 100 | 78.2 / 100 | 75.6 / 100 |
| A: hand keypoints + weighting (k65, weighted cost) | >=45 | 76.9 / 100 | 84.6 / 99 | 68.6 / 100 |
| A: hand keypoints + weighting (k65, weighted cost) | >=60 | 64.7 / 97 | 65.4 / 85 | 76.3 / 88 |

## snippet10

| configuration | band | ray | pinhole | rectify |
|---|---|---|---|---|
| round 5 (k16, score>=3, own residual, median) | all | 30.6 / 50 | 24.1 / 44 | 25.7 / 45 |
| round 5 (k16, score>=3, own residual, median) | >=45 | 23.9 / 40 | 19.9 / 33 | 21.3 / 34 |
| round 5 (k16, score>=3, own residual, median) | >=60 | 23.2 / 35 | 13.4 / 26 | 10.3 / 18 |
| + hand keypoints (k65, own residual, median) | all | 65.3 / 82 | 49.7 / 83 | 62.0 / 84 |
| + hand keypoints (k65, own residual, median) | >=45 | 46.4 / 60 | 33.7 / 62 | 41.0 / 57 |
| + hand keypoints (k65, own residual, median) | >=60 | 34.1 / 49 | 22.2 / 42 | 24.0 / 34 |
| + weighting only (k16, weighted cost) | all | 32.9 / 55 | 24.1 / 49 | 25.7 / 48 |
| + weighting only (k16, weighted cost) | >=45 | 26.5 / 41 | 21.6 / 36 | 23.3 / 36 |
| + weighting only (k16, weighted cost) | >=60 | 20.9 / 31 | 14.5 / 30 | 8.1 / 16 |
| + hand keypoints + uniform robust cost (k65, u_*) | all | 64.1 / 84 | 49.7 / 83 | 59.9 / 79 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=45 | 47.1 / 62 | 33.7 / 62 | 35.9 / 52 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=60 | 34.0 / 47 | 22.2 / 42 | 18.4 / 31 |
| A: hand keypoints + weighting (k65, weighted cost) | all | 61.0 / 84 | 49.5 / 83 | 59.8 / 83 |
| A: hand keypoints + weighting (k65, weighted cost) | >=45 | 44.3 / 61 | 34.9 / 62 | 40.0 / 58 |
| A: hand keypoints + weighting (k65, weighted cost) | >=60 | 33.5 / 47 | 22.2 / 41 | 22.2 / 33 |

## snippet3

| configuration | band | ray | pinhole | rectify |
|---|---|---|---|---|
| round 5 (k16, score>=3, own residual, median) | all | 18.5 / 37 | 13.7 / 34 | 15.3 / 32 |
| round 5 (k16, score>=3, own residual, median) | >=45 | 17.0 / 28 | 12.2 / 25 | 12.9 / 22 |
| round 5 (k16, score>=3, own residual, median) | >=60 | 10.4 / 21 | 7.3 / 17 | 4.0 / 9 |
| + hand keypoints (k65, own residual, median) | all | 38.9 / 60 | 34.8 / 62 | 40.0 / 64 |
| + hand keypoints (k65, own residual, median) | >=45 | 27.8 / 42 | 20.6 / 42 | 23.7 / 40 |
| + hand keypoints (k65, own residual, median) | >=60 | 17.6 / 30 | 11.5 / 28 | 9.8 / 20 |
| + weighting only (k16, weighted cost) | all | 16.9 / 35 | 13.2 / 30 | 12.7 / 29 |
| + weighting only (k16, weighted cost) | >=45 | 16.9 / 27 | 11.6 / 25 | 12.4 / 22 |
| + weighting only (k16, weighted cost) | >=60 | 10.0 / 17 | 7.2 / 17 | 3.6 / 8 |
| + hand keypoints + uniform robust cost (k65, u_*) | all | 39.9 / 62 | 34.8 / 62 | 39.2 / 62 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=45 | 26.4 / 40 | 20.6 / 42 | 21.4 / 35 |
| + hand keypoints + uniform robust cost (k65, u_*) | >=60 | 17.6 / 29 | 11.5 / 28 | 7.8 / 16 |
| A: hand keypoints + weighting (k65, weighted cost) | all | 36.9 / 60 | 36.4 / 62 | 41.1 / 65 |
| A: hand keypoints + weighting (k65, weighted cost) | >=45 | 26.7 / 42 | 20.4 / 42 | 23.4 / 38 |
| A: hand keypoints + weighting (k65, weighted cost) | >=60 | 18.3 / 31 | 11.8 / 27 | 9.2 / 18 |

## Chosen configurations (kp, score cut, cost)

- round 5 (k16, score>=3, own residual, median): ray = ('k16', '3', np.str_('orig')); pinhole = ('k16', '3', np.str_('orig')); rectify = ('k16', '3', np.str_('orig'))
- + hand keypoints (k65, own residual, median): ray = ('k65', '3', np.str_('orig')); pinhole = ('k65', '2', np.str_('orig')); rectify = ('k65', '2', np.str_('orig'))
- + weighting only (k16, weighted cost): ray = ('k16', '3', np.str_('w2_tls3')); pinhole = ('k16', '3', np.str_('w20_tls3')); rectify = ('k16', '3', np.str_('w10_tls3'))
- + hand keypoints + uniform robust cost (k65, u_*): ray = ('k65', '3', np.str_('u_tls5x3')); pinhole = ('k65', '2', np.str_('u_med')); rectify = ('k65', '2', np.str_('u_tls2x3'))
- A: hand keypoints + weighting (k65, weighted cost): ray = ('k65', '3', np.str_('w10_tls3')); pinhole = ('k65', '2', np.str_('w20_med')); rectify = ('k65', '2', np.str_('w10_tls1'))

## Paired per-sequence comparison (exact-recovery points, mean over sequences, 95 % sequence bootstrap, wins / losses)

| comparison | regime | band | difference | wins / losses |
|---|---|---|---|---|
| A ray vs round-5 ray | full | all | -12.8 [-35.9, +3.8] | 1 / 2 |
| A ray vs round-5 ray | full | >=45 | +2.6 [-22.4, +27.6] | 2 / 2 |
| A ray vs round-5 ray | full | >=60 | +2.6 [-30.8, +35.9] | 4 / 3 |
| A ray vs round-5 ray | snippet10 | all | +30.4 [+21.0, +38.5] | 11 / 0 |
| A ray vs round-5 ray | snippet10 | >=45 | +20.4 [+12.8, +28.3] | 11 / 1 |
| A ray vs round-5 ray | snippet10 | >=60 | +10.4 [+4.8, +16.2] | 11 / 1 |
| A ray vs round-5 ray | snippet3 | all | +18.4 [+12.8, +24.0] | 12 / 0 |
| A ray vs round-5 ray | snippet3 | >=45 | +9.7 [+4.7, +14.2] | 11 / 1 |
| A ray vs round-5 ray | snippet3 | >=60 | +7.9 [+5.1, +11.0] | 11 / 0 |
| A ray vs A pinhole | full | all | -1.3 [-23.1, +17.3] | 2 / 2 |
| A ray vs A pinhole | full | >=45 | -7.7 [-25.0, +1.9] | 1 / 1 |
| A ray vs A pinhole | full | >=60 | -0.6 [-26.9, +22.4] | 5 / 2 |
| A ray vs A pinhole | snippet10 | all | +11.5 [+2.7, +20.5] | 9 / 3 |
| A ray vs A pinhole | snippet10 | >=45 | +9.4 [-0.3, +19.7] | 7 / 5 |
| A ray vs A pinhole | snippet10 | >=60 | +11.3 [+4.3, +19.7] | 10 / 1 |
| A ray vs A pinhole | snippet3 | all | +0.4 [-9.5, +9.7] | 7 / 5 |
| A ray vs A pinhole | snippet3 | >=45 | +6.3 [-1.2, +11.6] | 11 / 1 |
| A ray vs A pinhole | snippet3 | >=60 | +6.5 [+2.1, +11.2] | 10 / 2 |
| A ray vs A rectify | full | all | +1.3 [-4.5, +9.0] | 1 / 2 |
| A ray vs A rectify | full | >=45 | +8.3 [+0.0, +25.0] | 1 / 0 |
| A ray vs A rectify | full | >=60 | -11.5 [-33.3, +4.5] | 2 / 2 |
| A ray vs A rectify | snippet10 | all | +1.2 [-4.1, +8.3] | 4 / 7 |
| A ray vs A rectify | snippet10 | >=45 | +4.4 [-1.0, +10.5] | 8 / 4 |
| A ray vs A rectify | snippet10 | >=60 | +11.3 [+5.8, +17.2] | 9 / 1 |
| A ray vs A rectify | snippet3 | all | -4.3 [-9.9, +0.5] | 2 / 6 |
| A ray vs A rectify | snippet3 | >=45 | +3.3 [-0.6, +7.3] | 7 / 3 |
| A ray vs A rectify | snippet3 | >=60 | +9.1 [+5.9, +12.2] | 12 / 0 |
| A ray vs best-tuned pinhole (k65 uniform) | full | all | -1.3 [-23.7, +17.9] | 2 / 2 |
| A ray vs best-tuned pinhole (k65 uniform) | full | >=45 | -7.1 [-25.0, +3.8] | 1 / 1 |
| A ray vs best-tuned pinhole (k65 uniform) | full | >=60 | +0.0 [-27.6, +24.4] | 5 / 2 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet10 | all | +11.3 [+3.4, +19.9] | 9 / 3 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet10 | >=45 | +10.7 [+2.0, +19.9] | 7 / 3 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet10 | >=60 | +11.3 [+4.6, +19.1] | 11 / 1 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet3 | all | +2.0 [-7.7, +11.5] | 7 / 5 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet3 | >=45 | +6.1 [-1.7, +11.8] | 10 / 2 |
| A ray vs best-tuned pinhole (k65 uniform) | snippet3 | >=60 | +6.7 [+2.1, +11.4] | 9 / 2 |
| A ray vs best-tuned rectify (k65 uniform) | full | all | -13.5 [-35.9, +3.2] | 1 / 3 |
| A ray vs best-tuned rectify (k65 uniform) | full | >=45 | +2.6 [-19.9, +25.0] | 2 / 1 |
| A ray vs best-tuned rectify (k65 uniform) | full | >=60 | -1.9 [-28.8, +24.4] | 3 / 2 |
| A ray vs best-tuned rectify (k65 uniform) | snippet10 | all | +1.1 [-6.6, +10.5] | 4 / 7 |
| A ray vs best-tuned rectify (k65 uniform) | snippet10 | >=45 | +8.4 [+1.2, +15.4] | 9 / 2 |
| A ray vs best-tuned rectify (k65 uniform) | snippet10 | >=60 | +15.2 [+8.2, +22.0] | 10 / 1 |
| A ray vs best-tuned rectify (k65 uniform) | snippet3 | all | -2.4 [-8.0, +3.0] | 4 / 7 |
| A ray vs best-tuned rectify (k65 uniform) | snippet3 | >=45 | +5.3 [+1.7, +8.5] | 11 / 1 |
| A ray vs best-tuned rectify (k65 uniform) | snippet3 | >=60 | +10.5 [+7.8, +13.2] | 12 / 0 |

## Tuning-split selection scores (top 5 per method)

- ray: ('k65', '3', np.str_('w10_tls3')) 54.6; ('k65', '3', np.str_('u_tls5x3')) 54.3; ('k65', '3', np.str_('u_tls10x2')) 54.2; ('k65', '3', np.str_('u_tls20x1')) 54.2; ('k65', '3', np.str_('w20_tls2')) 54.0
- pinhole: ('k65', '2', np.str_('w20_med')) 44.8; ('k65', '2', np.str_('u_med')) 43.1; ('k65', '2', np.str_('orig')) 43.1; ('k65', '2', np.str_('u_tls20x3')) 42.9; ('k65', '2', np.str_('w20_tls2')) 42.2
- rectify: ('k65', '2', np.str_('u_tls2x3')) 46.8; ('k65', '2', np.str_('u_tls10x1')) 46.4; ('k65', '2', np.str_('u_tls5x2')) 46.4; ('k65', '2', np.str_('u_tls5x1')) 45.3; ('k65', '2', np.str_('u_tls5x3')) 44.9
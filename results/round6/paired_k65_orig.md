# Paired comparison: hand keypoints (k65) with round 5's own cost (median), score >= 3 for every method; no tuned parameter

| comparison | regime | band | ours | other | difference [95 % seq. bootstrap] | wins / losses |
|---|---|---|---|---|---|---|
| k65 ray vs round-5 ray (k16) | full | all | 90.4 | 89.7 | +0.6 [-18.6, +23.7] | 1 / 3 |
| k65 ray vs round-5 ray (k16) | full | >=45 | 80.1 | 74.4 | +5.8 [-19.2, +28.8] | 3 / 1 |
| k65 ray vs round-5 ray (k16) | full | >=60 | 77.6 | 62.2 | +15.4 [-12.8, +42.9] | 4 / 1 |
| k65 ray vs round-5 ray (k16) | snippet10 | all | 65.3 | 30.6 | +34.7 [+24.5, +45.2] | 12 / 0 |
| k65 ray vs round-5 ray (k16) | snippet10 | >=45 | 46.4 | 23.9 | +22.4 [+13.1, +31.3] | 11 / 1 |
| k65 ray vs round-5 ray (k16) | snippet10 | >=60 | 34.1 | 23.2 | +10.9 [+4.3, +17.3] | 10 / 2 |
| k65 ray vs round-5 ray (k16) | snippet3 | all | 38.9 | 18.5 | +20.4 [+14.9, +25.5] | 12 / 0 |
| k65 ray vs round-5 ray (k16) | snippet3 | >=45 | 27.8 | 17.0 | +10.8 [+6.6, +14.9] | 11 / 1 |
| k65 ray vs round-5 ray (k16) | snippet3 | >=60 | 17.6 | 10.4 | +7.3 [+3.7, +11.3] | 11 / 1 |
| k65 ray vs k65 pinhole | full | all | 90.4 | 82.7 | +7.7 [-1.9, +25.0] | 1 / 1 |
| k65 ray vs k65 pinhole | full | >=45 | 80.1 | 78.8 | +1.3 [-17.3, +18.6] | 2 / 1 |
| k65 ray vs k65 pinhole | full | >=60 | 77.6 | 57.7 | +19.9 [-12.8, +50.6] | 6 / 1 |
| k65 ray vs k65 pinhole | snippet10 | all | 65.3 | 46.3 | +19.0 [+7.7, +30.4] | 10 / 2 |
| k65 ray vs k65 pinhole | snippet10 | >=45 | 46.4 | 32.5 | +13.9 [+3.5, +25.5] | 8 / 4 |
| k65 ray vs k65 pinhole | snippet10 | >=60 | 34.1 | 18.6 | +15.5 [+9.1, +22.6] | 11 / 0 |
| k65 ray vs k65 pinhole | snippet3 | all | 38.9 | 29.0 | +9.9 [+2.0, +17.0] | 10 / 2 |
| k65 ray vs k65 pinhole | snippet3 | >=45 | 27.8 | 18.3 | +9.5 [+4.7, +13.7] | 11 / 1 |
| k65 ray vs k65 pinhole | snippet3 | >=60 | 17.6 | 11.8 | +5.9 [+0.7, +11.1] | 9 / 2 |
| k65 ray vs k65 rectify | full | all | 90.4 | 90.4 | +0.0 [-1.9, +1.9] | 1 / 1 |
| k65 ray vs k65 rectify | full | >=45 | 80.1 | 74.4 | +5.8 [-14.1, +26.3] | 2 / 1 |
| k65 ray vs k65 rectify | full | >=60 | 77.6 | 75.6 | +1.9 [+0.0, +5.8] | 1 / 0 |
| k65 ray vs k65 rectify | snippet10 | all | 65.3 | 55.7 | +9.6 [+3.8, +17.7] | 10 / 2 |
| k65 ray vs k65 rectify | snippet10 | >=45 | 46.4 | 31.6 | +14.7 [+8.2, +22.1] | 11 / 1 |
| k65 ray vs k65 rectify | snippet10 | >=60 | 34.1 | 18.2 | +15.9 [+9.9, +22.6] | 11 / 1 |
| k65 ray vs k65 rectify | snippet3 | all | 38.9 | 34.8 | +4.1 [-0.1, +8.5] | 8 / 4 |
| k65 ray vs k65 rectify | snippet3 | >=45 | 27.8 | 19.8 | +8.0 [+5.1, +11.0] | 12 / 0 |
| k65 ray vs k65 rectify | snippet3 | >=60 | 17.6 | 8.8 | +8.9 [+5.7, +12.0] | 10 / 1 |

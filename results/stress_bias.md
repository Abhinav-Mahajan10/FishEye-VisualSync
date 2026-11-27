# Pinhole bias vs timing signal, by off-axis angle (16 joints, selected sequences)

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
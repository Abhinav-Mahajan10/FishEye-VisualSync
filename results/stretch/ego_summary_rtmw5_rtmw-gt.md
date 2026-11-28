# Head-mounted fisheye (UnrealEgo-RW, 12 sequences): egocentric heatmap joints

Exact / within ±1 frame (mean |error| in frames). Ego confidence >= 0.4; rtmw score >= 5. `sync` pairing leaks the true synchronisation into the joints and is a reference only.

| source | regime | off-axis band | ray | pinhole | rectify | trials per method |
|---|---|---|---|---|---|---|
| gt | full | all | 100 / 100 % (0.00) | 100 / 100 % (0.00) | 100 / 100 % (0.00) | 156 |
| gt | full | >=45 | 100 / 100 % (0.00) | 83 / 92 % (1.15) | 100 / 100 % (0.00) | 156 |
| gt | full | >=60 | 100 / 100 % (0.00) | 56 / 78 % (2.35) | 100 / 100 % (0.00) | 156 |
| gt | snippet10 | all | 100 / 100 % (0.06) | 99 / 100 % (0.07) | 100 / 100 % (0.04) | 936 |
| gt | snippet10 | >=45 | 100 / 100 % (0.06) | 33 / 52 % (3.84) | 100 / 100 % (0.06) | 936 |
| gt | snippet10 | >=60 | 100 / 100 % (0.03) | 23 / 37 % (5.39) | 88 / 89 % (0.74) | 936 |
| gt | snippet3 | all | 98 / 99 % (0.13) | 94 / 98 % (0.20) | 98 / 99 % (0.13) | 936 |
| gt | snippet3 | >=45 | 98 / 99 % (0.14) | 21 / 39 % (4.75) | 98 / 99 % (0.12) | 936 |
| gt | snippet3 | >=60 | 93 / 94 % (0.43) | 13 / 26 % (6.33) | 65 / 67 % (2.37) | 936 |
| rtmw | full | all | 63 / 87 % (2.06) | 56 / 78 % (2.99) | 62 / 86 % (2.09) | 156 |
| rtmw | full | >=45 | 65 / 83 % (1.63) | 39 / 82 % (1.75) | 63 / 82 % (1.62) | 156 |
| rtmw | full | >=60 | 60 / 72 % (1.77) | 8 / 60 % (2.97) | 51 / 63 % (2.56) | 156 |
| rtmw | snippet10 | all | 32 / 47 % (3.72) | 22 / 38 % (5.01) | 28 / 42 % (4.00) | 936 |
| rtmw | snippet10 | >=45 | 24 / 34 % (3.82) | 14 / 29 % (4.52) | 19 / 28 % (4.14) | 936 |
| rtmw | snippet10 | >=60 | 13 / 21 % (4.99) | 7 / 15 % (5.92) | 6 / 9 % (6.73) | 936 |
| rtmw | snippet3 | all | 19 / 30 % (5.04) | 15 / 26 % (5.40) | 16 / 26 % (5.26) | 936 |
| rtmw | snippet3 | >=45 | 12 / 19 % (5.09) | 9 / 17 % (5.05) | 9 / 15 % (5.09) | 936 |
| rtmw | snippet3 | >=60 | 6 / 10 % (6.54) | 3 / 7 % (6.80) | 2 / 4 % (7.82) | 936 |

## Zero-offset |residual| (px; median / p90; pairs)

- gt pinhole: 1.36 / 13.9 (36931)
- gt ray: 7.44e-06 / 1.83e-05 (36931)
- gt rectify: 1.08e-05 / 2.89e-05 (33683)
- rtmw pinhole: 5.55 / 18.3 (1289)
- rtmw ray: 3.77 / 10.8 (1289)
- rtmw rectify: 5.04 / 15.1 (1152)

## 2D distance from projected GT joints, kept observations (px on 872 px images; median / p90 / n)

| source | head | neck | shoulder | elbow | hand | hip | knee | foot | toe |
|---|---|---|---|---|---|---|---|---|---|
| gt | 0 / 0 / 5214 | 0 / 0 / 5214 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 |
| rtmw | 277 / 293 / 519 | – | 43 / 56 / 9 | 13 / 27 / 1425 | 14 / 28 / 3414 | 14 / 17 / 39 | 17 / 202 / 66 | 29 / 301 / 129 | 117 / 325 / 120 |
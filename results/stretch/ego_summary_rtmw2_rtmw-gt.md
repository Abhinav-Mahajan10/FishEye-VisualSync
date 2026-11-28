# Head-mounted fisheye (UnrealEgo-RW, 12 sequences): egocentric heatmap joints

Exact / within ±1 frame (mean |error| in frames). Ego confidence >= 0.4; rtmw score >= 2. `sync` pairing leaks the true synchronisation into the joints and is a reference only.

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
| rtmw | full | all | 79 / 99 % (0.21) | 67 / 100 % (0.33) | 74 / 100 % (0.26) | 156 |
| rtmw | full | >=45 | 70 / 97 % (0.83) | 75 / 92 % (1.17) | 60 / 92 % (1.43) | 156 |
| rtmw | full | >=60 | 53 / 74 % (1.78) | 53 / 71 % (2.13) | 29 / 63 % (1.94) | 156 |
| rtmw | snippet10 | all | 42 / 65 % (3.02) | 33 / 59 % (4.06) | 32 / 56 % (4.04) | 936 |
| rtmw | snippet10 | >=45 | 25 / 47 % (5.27) | 20 / 38 % (6.15) | 17 / 32 % (6.64) | 936 |
| rtmw | snippet10 | >=60 | 20 / 33 % (6.26) | 12 / 26 % (7.02) | 7 / 16 % (8.04) | 936 |
| rtmw | snippet3 | all | 18 / 33 % (5.76) | 15 / 33 % (6.14) | 16 / 31 % (6.24) | 936 |
| rtmw | snippet3 | >=45 | 13 / 25 % (7.14) | 10 / 22 % (7.20) | 10 / 22 % (7.41) | 936 |
| rtmw | snippet3 | >=60 | 11 / 20 % (7.14) | 6 / 17 % (7.99) | 3 / 11 % (8.22) | 936 |

## Zero-offset |residual| (px; median / p90; pairs)

- gt pinhole: 1.36 / 13.9 (36931)
- gt ray: 7.44e-06 / 1.83e-05 (36931)
- gt rectify: 1.08e-05 / 2.89e-05 (33683)
- rtmw pinhole: 13 / 61.1 (17661)
- rtmw ray: 11.3 / 57.3 (17661)
- rtmw rectify: 14.6 / 65.8 (15663)

## 2D distance from projected GT joints, kept observations (px on 872 px images; median / p90 / n)

| source | head | neck | shoulder | elbow | hand | hip | knee | foot | toe |
|---|---|---|---|---|---|---|---|---|---|
| gt | 0 / 0 / 5214 | 0 / 0 / 5214 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 | 0 / 0 / 10428 |
| rtmw | 250 / 286 / 5192 | 75 / 104 / 2816 | 25 / 75 / 7207 | 21 / 57 / 7338 | 18 / 60 / 7892 | 42 / 123 / 5416 | 74 / 254 / 4952 | 112 / 340 / 5172 | 202 / 372 / 6579 |
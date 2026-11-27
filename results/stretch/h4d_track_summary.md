# Harmony4D with CoTracker3 tracks (12 pairs, 3 subsequences, 300 frames, 13 offsets)

| source | cost | bin | ray exact / ±1 | pinhole exact / ±1 | rectify exact / ±1 |
|---|---|---|---|---|---|
| cotracker | huber | 0-45 | 51 % / 97 % | 38 % / 97 % | 44 % / 95 % |
| cotracker | huber | 45-90 | 69 % / 97 % | 44 % / 62 % | 69 % / 97 % |
| cotracker | huber | 90-135 | 28 % / 82 % | 36 % / 87 % | 26 % / 69 % |
| cotracker | huber | 135-180 | 41 % / 67 % | 36 % / 59 % | 36 % / 62 % |
| cotracker | huber | all | 47 % / 86 % | 38 % / 76 % | 44 % / 81 % |
| cotracker | median | 0-45 | 49 % / 92 % | 46 % / 79 % | 49 % / 92 % |
| cotracker | median | 45-90 | 62 % / 82 % | 51 % / 72 % | 51 % / 87 % |
| cotracker | median | 90-135 | 56 % / 90 % | 21 % / 77 % | 54 % / 87 % |
| cotracker | median | 135-180 | 33 % / 59 % | 44 % / 64 % | 38 % / 56 % |
| cotracker | median | all | 50 % / 81 % | 40 % / 73 % | 48 % / 81 % |
| gt | huber | 0-45 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | huber | 45-90 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | huber | 90-135 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | huber | 135-180 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | huber | all | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | median | 0-45 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | median | 45-90 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | median | 90-135 | 100 % / 100 % | 100 % / 100 % | 100 % / 100 % |
| gt | median | 135-180 | 100 % / 100 % | 77 % / 100 % | 100 % / 100 % |
| gt | median | all | 100 % / 100 % | 94 % / 100 % | 100 % / 100 % |

## Zero-offset |residual| (px, 4K pixels; median / p90), all pairs pooled

- gt ray: 5.52e-14 / 1.62e-13  (109033 pairs)
- gt pinhole: 2.81 / 15  (109033 pairs)
- gt rectify: 1.05e-13 / 4e-13  (109033 pairs)
- cotracker ray: 3.84 / 26.5  (13790 pairs)
- cotracker pinhole: 7.07 / 32  (13790 pairs)
- cotracker rectify: 0.679 / 4.62  (13790 pairs)

## CoTracker3 track distance from projected GT joints (4K px; median / p90)

- head: 33.0 / 194.6
- shoulder: 49.8 / 219.5
- elbow: 119.1 / 350.0
- hand: 150.1 / 592.1
- hip: 58.3 / 234.3
- knee: 66.8 / 294.4
- foot: 91.8 / 406.1
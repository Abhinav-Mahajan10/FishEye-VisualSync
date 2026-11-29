# Stretch-goal trials with RTMW whole-body keypoints (round 6)

| robust cost | method | trials | exact | within ±1 | mean err (frames) | exact per sequence (S1 / S9 / S11) |
|---|---|---|---|---|---|---|
| median | ray | 39 | 94.9 % | 100.0 % | 0.05 | 100 % / 100 % / 85 % |
| huber | ray | 39 | 100.0 % | 100.0 % | 0.00 | 100 % / 100 % / 100 % |
| median | pinhole | 39 | 94.9 % | 100.0 % | 0.05 | 100 % / 100 % / 85 % |
| huber | pinhole | 39 | 97.4 % | 100.0 % | 0.03 | 100 % / 100 % / 92 % |
| median | rectify | 39 | 94.9 % | 100.0 % | 0.05 | 100 % / 100 % / 85 % |
| huber | rectify | 39 | 97.4 % | 100.0 % | 0.03 | 100 % / 100 % / 92 % |
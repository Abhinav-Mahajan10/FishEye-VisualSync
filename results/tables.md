# Offset recovery tables


## UnrealEgo2: 25 sequences x 13 injected offsets [-12, -8, -5, -3, -2, -1, 0, 1, 2, 3, 5, 8, 12], search ±15, clips of T-24 frames


### UnrealEgo2, 16 benchmark joints

| method | robust cost | trials | exact recovery | within ±1 | mean err (frames) | median err (frames) |
|---|---|---|---|---|---|---|
| ray + tangent Sampson (ours) | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| ray + tangent Sampson (ours) | median | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | median | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | median | 325 | 100.0 % | 100.0 % | 0.000 | 0 |

### UnrealEgo2, all 87 joints

| method | robust cost | trials | exact recovery | within ±1 | mean err (frames) | median err (frames) |
|---|---|---|---|---|---|---|
| ray + tangent Sampson (ours) | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| ray + tangent Sampson (ours) | median | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | median | 325 | 99.1 % | 100.0 % | 0.009 | 0 |
| rectify 120° + Sampson | huber | 325 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | median | 325 | 100.0 % | 100.0 % | 0.000 | 0 |

## UnrealEgo-RW: 8 sequences x 13 injected offsets [-12, -8, -5, -3, -2, -1, 0, 1, 2, 3, 5, 8, 12], search ±15, clips of T-24 frames


### UnrealEgo-RW, 16 benchmark joints, per-session rig pose

| method | robust cost | trials | exact recovery | within ±1 | mean err (frames) | median err (frames) |
|---|---|---|---|---|---|---|
| ray + tangent Sampson (ours) | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| ray + tangent Sampson (ours) | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |

### UnrealEgo-RW, 16 benchmark joints, one pooled rig pose (~1-2° off per session)

| method | robust cost | trials | exact recovery | within ±1 | mean err (frames) | median err (frames) |
|---|---|---|---|---|---|---|
| ray + tangent Sampson (ours) | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| ray + tangent Sampson (ours) | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| pinhole Sampson on distorted pixels | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | huber | 104 | 100.0 % | 100.0 % | 0.000 | 0 |
| rectify 120° + Sampson | median | 104 | 100.0 % | 100.0 % | 0.000 | 0 |

## Extra: 10/5/3-frame snippet aligned against the whole other stream (median cost)

Offsets ±1, ±3, ±8; 8 random snippet starts per sequence; 16 joints; per-session pose. '>60°' keeps only observations more than 60° off the optical axis in both views. A trial with no usable observations counts as a failure.

| dataset | observations | noise σ (px) | snippet N | ray | pinhole | rectify |
|---|---|---|---|---|---|---|
| rw | all | 0 | 3 | 100 % | 94 % | 100 % |
| rw | all | 0 | 5 | 100 % | 94 % | 100 % |
| rw | all | 0 | 10 | 100 % | 98 % | 100 % |
| rw | all | 2 | 3 | 98 % | 89 % | 97 % |
| rw | all | 2 | 5 | 100 % | 92 % | 100 % |
| rw | all | 2 | 10 | 100 % | 98 % | 100 % |
| rw | >60° only | 0 | 3 | 73 % | 10 % | 14 % |
| rw | >60° only | 0 | 5 | 88 % | 15 % | 20 % |
| rw | >60° only | 0 | 10 | 94 % | 25 % | 34 % |
| rw | >60° only | 2 | 3 | 34 % | 7 % | 5 % |
| rw | >60° only | 2 | 5 | 52 % | 12 % | 12 % |
| rw | >60° only | 2 | 10 | 68 % | 12 % | 12 % |
| ue2 | all | 0 | 3 | 100 % | 81 % | 100 % |
| ue2 | all | 0 | 5 | 100 % | 89 % | 100 % |
| ue2 | all | 0 | 10 | 100 % | 93 % | 100 % |
| ue2 | all | 2 | 3 | 98 % | 83 % | 95 % |
| ue2 | all | 2 | 5 | 98 % | 86 % | 98 % |
| ue2 | all | 2 | 10 | 98 % | 92 % | 99 % |
| ue2 | >60° only | 0 | 3 | 49 % | 5 % | 18 % |
| ue2 | >60° only | 0 | 5 | 59 % | 6 % | 26 % |
| ue2 | >60° only | 0 | 10 | 69 % | 9 % | 33 % |
| ue2 | >60° only | 2 | 3 | 25 % | 8 % | 9 % |
| ue2 | >60° only | 2 | 5 | 22 % | 6 % | 9 % |
| ue2 | >60° only | 2 | 10 | 38 % | 8 % | 19 % |

## Extra: full clips with Gaussian pixel noise on the annotations (median cost, 16 joints, 3 seeds)

| dataset | σ (px) | ray | pinhole | rectify |
|---|---|---|---|---|
| rw | 0.5 | 100.0 % | 100.0 % | 100.0 % |
| rw | 1 | 100.0 % | 100.0 % | 100.0 % |
| rw | 2 | 100.0 % | 100.0 % | 100.0 % |
| rw | 4 | 100.0 % | 100.0 % | 100.0 % |
| ue2 | 0.5 | 100.0 % | 100.0 % | 100.0 % |
| ue2 | 1 | 100.0 % | 100.0 % | 100.0 % |
| ue2 | 2 | 100.0 % | 100.0 % | 100.0 % |
| ue2 | 4 | 100.0 % | 100.0 % | 100.0 % |
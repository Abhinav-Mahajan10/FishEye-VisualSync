# Stretch goal: CoTracker3 tracks on UnrealEgo-RW video

## Zero-offset residuals with predicted tracks (|res| px; median / p90 / p99)

- ray: 4459 pairs, 4 / 25.5 / 89.6
- pinhole: 4459 pairs, 5.19 / 27.2 / 84.8
- rectify: 3849 pairs, 5.6 / 33.8 / 103

## Distance of predicted left tracks from the GT 2D joints (px, median / p90)

GT 2D is the projected mocap joint centre, so part of this is the seed surface point differing from the joint centre.

- head: 18.0 / 40.9
- neck: 19.4 / 51.5
- shoulder: 22.0 / 64.0
- elbow: 47.7 / 169.2
- hand: 56.9 / 258.7
- hip: 24.2 / 53.6
- knee: 42.7 / 101.2
- foot: 41.2 / 123.3
- toe: 42.5 / 109.4
"""Diagnostics for the Harmony4D CoTracker3 run.

1. Timing signal vs track noise: median |ray residual| on projected GT joints when camera b is
   shifted by one frame (the signal one frame of offset produces), next to the zero-offset
   residual of the CoTracker3 tracks (the noise floor), per pair.
2. Fraction of observations CoTracker3 marks visible, per pair.
3. Overlays: GT joints (green) vs CoTracker3 tracks (red, hollow = marked occluded) at three
   frames for one pair of each subsequence. Output: results/stretch/h4d_track_overlay_*.jpg,
   results/stretch/h4d_track_diag.md
"""
import csv
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402

TD = f"{RESULTS}/stretch/h4d_tracks"
pairs = list(csv.DictReader(open(f"{RESULTS}/h4d_track_pairs.csv")))
out = ["# Harmony4D CoTracker3 diagnostics\n",
       "Signal = median |ray residual| on GT joints with camera b one frame late. "
       "Noise = median |ray residual| of CoTracker3 tracks at the true offset. "
       "Visible = fraction of joint observations CoTracker3 marks visible in both views.\n",
       "| pair | axis angle | signal (px) | noise (px) | noise / signal | visible |", "|---|---|---|---|---|---|"]
done_overlay = set()
for p in pairs:
    sub, a, b = p["sub"], p["cam_a"], p["cam_b"]
    key = sub.replace("/", "__")
    za, zb = np.load(f"{TD}/{key}__{a}.npz"), np.load(f"{TD}/{key}__{b}.npz")
    T, M, offs = len(za["frames"]), int(za["max_inject"]), list(za["offsets"])
    k0 = offs.index(0)
    rig = H.load_rig(sub)
    frames, X, Cf = H.load_joints(sub); X, Cf, frames = X[:T], Cf[:T], frames[:T]
    ca, cb = rig[a]["cam"], rig[b]["cam"]
    gta = ca.project(H.to_camera(rig[a]["A"], X)); gtb = cb.project(H.to_camera(rig[b]["A"], X))
    R, t = H.relative_pose(rig[a]["A"], rig[b]["A"])
    ray = make_methods(ca, cb, R, t)[0]
    li = np.arange(M, T - M)
    ray.prepare(gta, gtb); ray.valid_l &= Cf; ray.valid_r &= Cf
    r1 = ray.residual(li, li - 1)[ray.valid_l[li] & ray.valid_r[li - 1]]
    sig = np.median(np.abs(r1[np.isfinite(r1)]))
    ua, ub = za["tracks"][:, k0], zb["tracks"][:, k0]
    va, vb = za["vis"][:, k0] > 0.5, zb["vis"][:, k0] > 0.5
    ray.prepare(ua, ub); ray.valid_l &= va & Cf; ray.valid_r &= vb & Cf
    m = ray.valid_l[li] & ray.valid_r[li]
    r0 = ray.residual(li, li)[m]
    noise = np.median(np.abs(r0[np.isfinite(r0)]))
    vis = (va[li] & vb[li] & Cf[li]).sum() / max(1, Cf[li].sum())
    out.append(f"| {sub.split('/')[0]} {a}-{b} | {float(p['axis_angle']):.0f}° | {sig:.1f} | {noise:.1f} | "
               f"{noise / sig:.2f} | {100 * vis:.0f} % |")
    if sub not in done_overlay:
        done_overlay.add(sub)
        tiles = []
        for f in [M, T // 2, T - M - 1]:
            im = cv2.imread(os.path.join(H.ROOT, sub, "exo", a, "images", f"{frames[f]:05d}.jpg"))
            for j in range(gta.shape[1]):
                g, c = gta[f, j], ua[f, j]
                if np.all(np.isfinite(g)):
                    cv2.circle(im, tuple(int(x) for x in g), 14, (0, 255, 0), -1)
                if np.all(np.isfinite(c)):
                    cv2.circle(im, tuple(int(x) for x in c), 18, (0, 0, 255), -1 if va[f, j] else 4)
                    if np.all(np.isfinite(g)):
                        cv2.line(im, tuple(int(x) for x in g), tuple(int(x) for x in c), (0, 255, 255), 3)
            cv2.putText(im, f"{a} frame {frames[f]}", (40, 120), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 6)
            tiles.append(cv2.resize(im, (im.shape[1] // 3, im.shape[0] // 3), interpolation=cv2.INTER_AREA))
        cv2.imwrite(f"{RESULTS}/stretch/h4d_track_overlay_{sub.split('/')[0]}.jpg", np.concatenate(tiles, 1),
                    [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(out[-1], flush=True)
open(f"{RESULTS}/stretch/h4d_track_diag.md", "w").write("\n".join(out) + "\n")

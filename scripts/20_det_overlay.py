"""Overlays of RTMW detections (red, score >= 3; hollow = below threshold) vs projected GT
joints (green) for one Harmony4D camera per subsequence and one RW view, at three frames.
Output: results/stretch/det_overlay_<name>.jpg
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS  # noqa: E402

D = os.path.join(os.path.dirname(__file__), "..", "data", "cache", "det")
for key, name, scale in [("h4d__01_hugging__002_hugging__cam03", "h4d_hugging", 3),
                         ("h4d__06_sword3__001_sword3__cam14", "h4d_sword3", 3),
                         ("h4d__08_ballroom2__007_ballroom2__cam07", "h4d_ballroom2", 3),
                         ("rw__studio__2023_08_23__S9__seq_1-0-0__left", "rw_S9_left", 1)]:
    z, g = np.load(f"{D}/det_{key}.npz"), np.load(f"{D}/gt_{key}.npz")
    kp, sc, uv, paths = z["kp"], z["score"], g["uv"], g["paths"]
    T = len(paths); tiles = []
    r = 14 if scale == 3 else 5
    for f in [12, T // 2, T - 13]:
        im = cv2.imread(str(paths[f]))
        for j in range(kp.shape[1]):
            gj, dj = uv[f, j], kp[f, j]
            if np.all(np.isfinite(gj)):
                cv2.circle(im, tuple(int(x) for x in gj), r, (0, 255, 0), -1)
            if np.all(np.isfinite(dj)):
                ok = sc[f, j] >= 3
                cv2.circle(im, tuple(int(x) for x in dj), int(r * 1.3), (0, 0, 255), -1 if ok else max(2, r // 4))
                if ok and np.all(np.isfinite(gj)):
                    cv2.line(im, tuple(int(x) for x in gj), tuple(int(x) for x in dj), (0, 255, 255), max(1, r // 5))
        tiles.append(cv2.resize(im, (im.shape[1] // scale, im.shape[0] // scale), interpolation=cv2.INTER_AREA))
    cv2.imwrite(f"{RESULTS}/stretch/det_overlay_{name}.jpg", np.concatenate(tiles, 1), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print(name)

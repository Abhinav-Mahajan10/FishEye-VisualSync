"""Round 6 rows for the README stretch-goal table: the same 39 trials as the CoTracker3 stretch goal
(3 RW sequences x 13 injected offsets, full clips T - 24, candidates ±15, median and Huber δ = 2 px,
fisheye_sync.search unchanged), with RTMW whole-body keypoints (body 0-22 + hands 91-132,
score >= 3; scripts/25_det_full.py) instead of CoTracker3 tracks.
Output: results/round6/stretch_wholebody.md
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import cost_curve, estimate_offset, make_clips  # noqa: E402

SEQS = ["studio/2023_01_17/S1/seq_3-0-9", "studio/2023_08_23/S9/seq_1-0-0", "studio/2023_08_25/S11/seq_1-1-13"]
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
CAND, M = np.arange(-15, 16), 12
K65 = list(range(23)) + list(range(91, 133))
DET = os.path.join(os.path.dirname(__file__), "..", "data", "cache", "det133")
cl, cr = cameras("rw")
res = {}
for seq in SEQS:
    key = seq.replace("/", "__")
    name = [x for x in data.seq_dirs("rw") if x[0] == seq][0][0]
    R, t = load_pose("rw", name)
    zl, zr = (np.load(f"{DET}/{key}__{s}.npz") for s in ("left", "right"))
    UL, UR = zl["kp"][:, K65].astype(float), zr["kp"][:, K65].astype(float)
    SL, SR = zl["score_mean"][:, K65], zr["score_mean"][:, K65]
    for m in make_methods(cl, cr, R, t):
        m.prepare(UL, UR); m.valid_l &= SL >= 3; m.valid_r &= SR >= 3
        for kind in ("median", "huber"):
            for d in OFFSETS:
                li, ri = make_clips(len(UL), d, M)
                c, _ = cost_curve(m, li, ri, CAND, kind=kind, huber_delta=2.0)
                e = estimate_offset(c, CAND)
                res.setdefault((kind, m.name), []).append((seq, np.nan if e is None else abs(e - d)))

out = ["# Stretch-goal trials with RTMW whole-body keypoints (round 6)\n",
       "| robust cost | method | trials | exact | within ±1 | mean err (frames) | exact per sequence (S1 / S9 / S11) |",
       "|---|---|---|---|---|---|---|"]
for (kind, m), v in res.items():
    e = np.array([x[1] for x in v], float)
    per = " / ".join(f"{100 * np.mean([x[1] == 0 for x in v if x[0] == s]):.0f} %" for s in SEQS)
    out.append(f"| {kind} | {m} | {len(e)} | {100 * np.mean(e == 0):.1f} % | {100 * np.mean(e <= 1):.1f} % | "
               f"{np.nanmean(e):.2f} | {per} |")
txt = "\n".join(out)
open(os.path.join(RESULTS, "round6", "stretch_wholebody.md"), "w").write(txt)
print(txt)

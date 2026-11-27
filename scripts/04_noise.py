"""EXTRA diagnostic (not in the original plan): robustness to pixel noise on the tracks.

The clean annotations do not separate the methods (all recover every offset), so we
perturb the existing 2D joint annotations with i.i.d. Gaussian pixel noise (sigma px,
independently per view and frame) and rerun the same offset search. Nothing is
rendered; only the provided annotations are perturbed.
"""
import csv
import json

import numpy as np

from common import RESULTS, cameras, data, load_pose, selection_path
from fisheye_sync.methods import make_methods
from fisheye_sync.search import cost_curve, estimate_offset, make_clips

SIGMAS = [0.5, 1.0, 2.0, 4.0]
SEEDS = [0, 1, 2]
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
MAX_INJECT, CAND = 12, np.arange(-15, 16)

rows = []
for ds in ["ue2", "rw"]:
    cam_l, cam_r = cameras(ds)
    sel = json.load(open(selection_path(ds)))["selected"]
    for name, path in [(n, p) for n, p in data.seq_dirs(ds) if n in sel]:
        s = data.load_sequence(ds, name, path)
        T = len(s["frame_ids"])
        idx, _ = data.select_joints(s, ds, "16")
        R, t = load_pose(ds, name, "session")
        for sigma in SIGMAS:
            for seed in SEEDS:
                rng = np.random.default_rng(seed)
                uvl = s["uv_l"][:, idx] + rng.normal(0, sigma, s["uv_l"][:, idx].shape)
                uvr = s["uv_r"][:, idx] + rng.normal(0, sigma, s["uv_r"][:, idx].shape)
                for m in make_methods(cam_l, cam_r, R, t):
                    m.prepare(uvl, uvr)
                    for d in OFFSETS:
                        li, ri = make_clips(T, d, MAX_INJECT)
                        c, _ = cost_curve(m, li, ri, CAND, kind="median")
                        est = estimate_offset(c, CAND)
                        rows.append(dict(dataset=ds, seq=name, sigma=sigma, seed=seed, method=m.name,
                                         injected=d, estimate=est, error=abs(est - d)))
        print(ds, name, flush=True)
with open(f"{RESULTS}/noise.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

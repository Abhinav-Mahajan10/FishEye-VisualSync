"""EXTRA diagnostic: harder regimes, to find where the objectives differ.

Short snippet vs long stream: a left window of N frames (starting at a random frame)
is aligned against the whole right sequence, shifted by the injected offset d.
cost(c) = median over the window of |res(left[a+i], right[a+i+d-c])|, truth c = d.
Regimes: N in {3, 5, 10}, pixel noise sigma in {0, 2} px, and an observation subset:
  all        : every visible observation of the 16 joints
  peripheral : only observations more than 60 deg off the optical axis in BOTH views
               (a 120 deg rectified view cannot contain any of them)
"""
import csv
import json

import numpy as np

from common import RESULTS, cameras, data, load_pose, selection_path
from fisheye_sync.methods import make_methods
from fisheye_sync.search import robust_cost

NS, SIGMAS, SUBSETS = [3, 5, 10], [0.0, 2.0], ["all", "peripheral"]
OFFSETS = [1, -1, 3, -3, 8, -8]
SEARCH = 15
MARGIN = SEARCH + max(abs(d) for d in OFFSETS)
N_STARTS = 8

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
            rng = np.random.default_rng(0)
            uvl = s["uv_l"][:, idx] + (rng.normal(0, sigma, s["uv_l"][:, idx].shape) if sigma else 0)
            uvr = s["uv_r"][:, idx] + (rng.normal(0, sigma, s["uv_r"][:, idx].shape) if sigma else 0)
            ang_l = np.degrees(np.arccos(np.clip(cam_l.unproject(uvl)[..., 2], -1, 1)))
            ang_r = np.degrees(np.arccos(np.clip(cam_r.unproject(uvr)[..., 2], -1, 1)))
            methods = [m.prepare(uvl, uvr) for m in make_methods(cam_l, cam_r, R, t)]
            for N in NS:
                starts = rng.integers(MARGIN, T - MARGIN - N, size=N_STARTS)
                for a in starts:
                    for d in OFFSETS:
                        for m in methods:
                            for subset in SUBSETS:
                                costs = []
                                for c in range(-SEARCH, SEARCH + 1):
                                    gi = a + np.arange(N)
                                    gk = gi + d - c
                                    vis = m.valid_l[gi] & m.valid_r[gk]
                                    if subset == "peripheral":
                                        vis &= (ang_l[gi] > 60) & (ang_r[gk] > 60)
                                    r = m.residual(gi, gk)[vis]
                                    costs.append(robust_cost(r[np.isfinite(r)], "median"))
                                costs = np.array(costs)
                                if np.all(~np.isfinite(costs)):
                                    est, err = None, np.nan
                                else:
                                    est = int(np.nanargmin(costs)) - SEARCH; err = abs(est - d)
                                rows.append(dict(dataset=ds, seq=name, N=N, sigma=sigma, subset=subset,
                                                 method=m.name, start=int(a), injected=d,
                                                 estimate=est, error=err))
        print(ds, name, flush=True)
with open(f"{RESULTS}/hard.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader(); w.writerows(rows)

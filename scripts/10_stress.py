"""Stress tests on the existing annotations: where does the naive pinhole objective fail?

S1 failure map: snippet length N x off-axis band of the observations (clean GT joints).
   A left snippet of N frames is aligned against the whole right stream shifted by d.
   Band = max(off-axis angle in left, off-axis angle in right) of each correspondence,
   computed at the candidate pairing; only correspondences inside the band are used.
S2 sub-frame offsets from real frames only: keep every k-th frame; the right stream starts
   r original frames later, so the true offset is r/k (subsampled) frames. Continuous
   search: right observations are linearly interpolated in time (pixels, same for every
   method), candidates on a 0.02-frame grid within ±1.5 of the best integer candidate.
S3 scarce signal: only one joint type (hands / feet / elbows), snippet N in {5, 10}.
Outputs results/stress_*.csv
"""
import csv
import json

import numpy as np

from common import RESULTS, cameras, data, load_pose, selection_path
from fisheye_sync.methods import make_methods
from fisheye_sync.search import robust_cost

SEARCH = 15
OFFS = [1, -1, 3, -3, 8, -8]
MARGIN = SEARCH + 8
BANDS = [(0, 30), (30, 45), (45, 60), (60, 70), (70, 80)]
NS = [2, 3, 5, 10, 20, 40]
N_STARTS = 6


def snippet_estimate(m, a, N, d, mask_fn=None):
    costs = []
    for c in range(-SEARCH, SEARCH + 1):
        gi = a + np.arange(N); gk = gi + d - c
        vis = m.valid_l[gi] & m.valid_r[gk]
        if mask_fn is not None:
            vis &= mask_fn(gi, gk)
        r = m.residual(gi, gk)[vis]
        costs.append(robust_cost(r[np.isfinite(r)], "median"))
    costs = np.array(costs)
    if np.all(~np.isfinite(costs)):
        return None
    return int(np.nanargmin(costs)) - SEARCH


def write(name, rows):
    with open(f"{RESULTS}/stress_{name}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)


rows1, rows2, rows3 = [], [], []
for ds in ["ue2", "rw"]:
    cam_l, cam_r = cameras(ds)
    sel = json.load(open(selection_path(ds)))["selected"]
    for name, path in [(n, p) for n, p in data.seq_dirs(ds) if n in sel]:
        s = data.load_sequence(ds, name, path)
        T = len(s["frame_ids"])
        idx, types = data.select_joints(s, ds, "16")
        types = np.array(types)
        R, t = load_pose(ds, name, "session")
        uvl, uvr = s["uv_l"][:, idx], s["uv_r"][:, idx]
        ang_l = np.degrees(np.arccos(np.clip(cam_l.unproject(uvl)[..., 2], -1, 1)))
        ang_r = np.degrees(np.arccos(np.clip(cam_r.unproject(uvr)[..., 2], -1, 1)))
        methods = [m.prepare(uvl, uvr) for m in make_methods(cam_l, cam_r, R, t)]
        rng = np.random.default_rng(0)

        # ---------------- S1 failure map ----------------
        for N in NS + ["full"]:
            n_frames = (T - 2 * MARGIN) if N == "full" else N
            if n_frames < 2 or (N != "full" and T - 2 * MARGIN - N <= 0):
                continue
            starts = [MARGIN] if N == "full" else rng.integers(MARGIN, T - MARGIN - N, size=N_STARTS)
            for (lo, hi) in BANDS + [(0, 180)]:
                def band(gi, gk, lo=lo, hi=hi):
                    mx = np.maximum(ang_l[gi], ang_r[gk])
                    return (mx >= lo) & (mx < hi)
                for a in starts:
                    for d in OFFS:
                        for m in methods:
                            est = snippet_estimate(m, a, n_frames, d, band)
                            rows1.append(dict(dataset=ds, seq=name, N=N, band=f"{lo}-{hi}", method=m.name,
                                              injected=d, estimate=est,
                                              error=np.nan if est is None else abs(est - d)))

        # ---------------- S3 scarce signal ----------------
        for jt in ["hand", "foot", "elbow", "head"]:
            jmask = types == jt
            for N in [5, 10]:
                if T - 2 * MARGIN - N <= 0:
                    continue
                for a in rng.integers(MARGIN, T - MARGIN - N, size=N_STARTS):
                    for d in OFFS:
                        for m in methods:
                            est = snippet_estimate(m, a, N, d, lambda gi, gk: jmask[None, :])
                            rows3.append(dict(dataset=ds, seq=name, joint=jt, N=N, method=m.name,
                                              injected=d, estimate=est,
                                              error=np.nan if est is None else abs(est - d)))

        # ---------------- S2 sub-frame offsets ----------------
        for k in [2, 3, 4]:
            for r in range(k):
                true = r / k
                L = np.arange(0, T, k)                 # left frames (original index)
                Rf = np.arange(r, T, k)                # right frames
                nL, nR = len(L), len(Rf)
                if min(nL, nR) < 20:
                    continue
                for m in methods:
                    def cost(c, full=False):
                        # left i <-> right time i - c (subsampled units), linear interpolation
                        i = np.arange(nL)
                        tau = i - c
                        j0 = np.floor(tau).astype(int); w = tau - j0
                        ok = (j0 >= 0) & (j0 + 1 < nR)
                        i, j0, w = i[ok], j0[ok], w[ok]
                        if len(i) < 10:
                            return np.nan
                        gl = L[i]
                        uv_r = (1 - w)[:, None, None] * uvr[Rf[j0]] + w[:, None, None] * uvr[Rf[j0 + 1]]
                        vr = m.cam_r.in_image(uv_r) & m.valid_r[Rf[j0]] & m.valid_r[Rf[j0 + 1]]
                        sub = type(m)(m.cam_l, m.cam_r, m.R, m.t) if m.name != "rectify" else \
                            type(m)(m.cam_l, m.cam_r, m.R, m.t, fov_deg=m.fov_deg)
                        sub.prepare(uvl[gl], uv_r)
                        ii = np.arange(len(gl))
                        vis = m.valid_l[gl] & vr & sub.valid_l & sub.valid_r
                        res = sub.residual(ii, ii)[vis]
                        return robust_cost(res[np.isfinite(res)], "median")
                    ci = np.arange(-3, 4)
                    c_int = ci[int(np.nanargmin([cost(c) for c in ci]))]
                    grid = np.round(np.arange(c_int - 1.5, c_int + 1.5 + 1e-9, 0.02), 4)
                    cg = np.array([cost(c) for c in grid])
                    est = float(grid[int(np.nanargmin(cg))])
                    rows2.append(dict(dataset=ds, seq=name, k=k, r=r, true=true, method=m.name,
                                      estimate=est, error=abs(est - true),
                                      cost_at_truth=float(cost(true)), cost_min=float(np.nanmin(cg))))
        print(ds, name, flush=True)
        write("failure_map", rows1); write("subframe", rows2); write("scarce", rows3)

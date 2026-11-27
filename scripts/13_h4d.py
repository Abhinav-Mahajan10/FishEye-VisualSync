"""Harmony4D: wide-baseline, rotated GoPro fisheye pairs (the hard geometry for the pinhole).

Correspondences: the dataset's 3D joints (2 people x COCO-17) projected through each
camera's provided OPENCV_FISHEYE calibration (same construction as UnrealEgo's 2D joints).
Visible = inside the image, in the valid field of the model, joint confidence > 0.
Pairs: per subsequence (>= 64 frames), all camera pairs binned by the angle between their
optical axes; up to PAIRS_PER_BIN random pairs per bin with >= 50 % of joint observations
co-visible.
Experiments (same code as UnrealEgo): zero-offset residuals, full-clip offset recovery,
10/5/3-frame snippets, optional pixel noise. Output: results/h4d_*.csv
"""
import csv
import itertools
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit("/", 2)[0])
from common import RESULTS  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import cost_curve, estimate_offset, make_clips, robust_cost  # noqa: E402

BINS = [(0, 45), (45, 90), (90, 135), (135, 181)]
PAIRS_PER_BIN = 3
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
CAND = np.arange(-15, 16)
SNIP_N, SNIP_OFF, SNIP_STARTS = [3, 5, 10], [1, -1, 3, -3, 8, -8], 4
SIGMAS = [0.0, 3.0]
MIN_LEN = 64

pairs_rows, zero_rows, off_rows, snip_rows = [], [], [], []


TAG = "_test" if len(sys.argv) > 1 else ""


def write(name, rows):
    if rows:
        with open(f"{RESULTS}/h4d_{name}{TAG}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader(); w.writerows(rows)


ONLY = sys.argv[1:]
MAX_LEN = 400          # cap very long subsequences (first 400 frames) to bound runtime
for sub in H.subsequences():
    if ONLY and not any(o in sub for o in ONLY):
        continue
    frames, X, C = H.load_joints(sub)
    frames, X, C = frames[:MAX_LEN], X[:MAX_LEN], C[:MAX_LEN]
    T = len(frames)
    if T < MIN_LEN:
        continue
    rig = H.load_rig(sub)
    cams = sorted(rig)
    uv, vis = {}, {}
    for c in cams:
        Xc = H.to_camera(rig[c]["A"], X)
        uv[c] = rig[c]["cam"].project(Xc)
        vis[c] = rig[c]["cam"].in_image(uv[c]) & C & (Xc[..., 2] > 0)
    rng = np.random.default_rng(abs(hash(sub)) % 2**32)
    cand = {b: [] for b in BINS}
    for a, b in itertools.combinations(cams, 2):
        za = np.linalg.inv(rig[a]["A"])[:3, 2]; zb = np.linalg.inv(rig[b]["A"])[:3, 2]
        ang = np.degrees(np.arccos(np.clip(za @ zb / np.linalg.norm(za) / np.linalg.norm(zb), -1, 1)))
        R, t = H.relative_pose(rig[a]["A"], rig[b]["A"])
        cov = (vis[a] & vis[b]).mean()
        for bn in BINS:
            if bn[0] <= ang < bn[1] and cov >= 0.5:
                cand[bn].append((a, b, ang, np.linalg.norm(t), cov))
    chosen = []
    for bn in BINS:
        lst = cand[bn]
        for k in rng.permutation(len(lst))[:PAIRS_PER_BIN]:
            chosen.append(lst[k] + (f"{bn[0]}-{min(bn[1], 180)}",))
    for (a, b, ang, base, cov, bin_) in chosen:
        R, t = H.relative_pose(rig[a]["A"], rig[b]["A"])
        ca, cb = rig[a]["cam"], rig[b]["cam"]
        ang_a = np.degrees(np.arccos(np.clip(ca.unproject(uv[a])[..., 2], -1, 1)))
        ang_b = np.degrees(np.arccos(np.clip(cb.unproject(uv[b])[..., 2], -1, 1)))
        pairs_rows.append(dict(sub=sub, cam_a=a, cam_b=b, axis_angle=round(ang, 1), bin=bin_,
                               baseline_colmap=round(base, 3), covis=round(cov, 3), T=T,
                               median_offaxis_a=round(float(np.nanmedian(ang_a[vis[a]])), 1),
                               median_offaxis_b=round(float(np.nanmedian(ang_b[vis[b]])), 1)))
        for sigma in SIGMAS:
            r_ = np.random.default_rng(1)
            ua = uv[a] + (r_.normal(0, sigma, uv[a].shape) if sigma else 0)
            ub = uv[b] + (r_.normal(0, sigma, uv[b].shape) if sigma else 0)
            methods = []
            for m in make_methods(ca, cb, R, t):
                m.prepare(ua, ub)
                m.valid_l = m.valid_l & vis[a]; m.valid_r = m.valid_r & vis[b]
                methods.append(m)
            common = dict(sub=sub, cam_a=a, cam_b=b, bin=bin_, axis_angle=round(ang, 1), sigma=sigma)
            i = np.arange(T)
            for m in methods:
                r = m.residual(i, i)[m.valid_l & m.valid_r]
                r = np.abs(r[np.isfinite(r)])
                kept = (m.valid_l & m.valid_r).sum() / max((vis[a] & vis[b]).sum(), 1)
                zero_rows.append(dict(**common, method=m.name, n=len(r), kept_frac=round(float(kept), 4),
                                      med=float(np.median(r)) if len(r) else np.nan,
                                      p90=float(np.percentile(r, 90)) if len(r) else np.nan))
            for d in OFFSETS:
                li, ri = make_clips(T, d, 12)
                for m in methods:
                    for kind in ["median", "huber"]:
                        c, n = cost_curve(m, li, ri, CAND, kind=kind)
                        est = estimate_offset(c, CAND)
                        off_rows.append(dict(**common, method=m.name, robust=kind, injected=d, estimate=est,
                                             error=np.nan if est is None else abs(est - d)))
            margin = 15 + 8
            for N in SNIP_N:
                if T - 2 * margin - N <= 0:
                    continue
                for s0 in r_.integers(margin, T - margin - N, size=SNIP_STARTS):
                    for d in SNIP_OFF:
                        for m in methods:
                            costs = []
                            for c in CAND:
                                gi = s0 + np.arange(N); gk = gi + d - c
                                v = m.valid_l[gi] & m.valid_r[gk]
                                r = m.residual(gi, gk)[v]
                                costs.append(robust_cost(r[np.isfinite(r)], "median"))
                            costs = np.array(costs)
                            est = None if np.all(~np.isfinite(costs)) else int(CAND[np.nanargmin(costs)])
                            snip_rows.append(dict(**common, N=N, method=m.name, injected=d, estimate=est,
                                                  error=np.nan if est is None else abs(est - d)))
    print(sub, T, "frames,", len(chosen), "pairs", flush=True)
    write("pairs", pairs_rows); write("zero", zero_rows); write("offsets", off_rows); write("snippets", snip_rows)

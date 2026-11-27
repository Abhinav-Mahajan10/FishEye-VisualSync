"""Offset recovery with per-frame RTMW keypoints (18b_detect.py) vs projected GT joints.

Detections do not depend on the injected offset (no seeding), so the same arrays serve every
offset. An observation is used if its detector score >= THR (default 3; see TRACKS doc) and it
is inside the model's valid image field.
Regimes:
- full: both clips T - 24 frames long (make_clips), as in rounds 1-3;
- snippet N (3, 10): an N-frame left snippet against the whole right clip, 6 random starts per
  (pair, offset), as in round 2.
Harmony4D: the 12 pairs of results/h4d_track_pairs.csv. UnrealEgo-RW: the 3 sequences with
video, left/right rig with the per-session pose.
Output: results/stretch/det_offsets.csv, det_summary.md
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import cost_curve, estimate_offset, make_clips, robust_cost  # noqa: E402

THR = float(os.environ.get("DET_THR", 3))
SUF = "" if THR == 3 else f"_thr{THR:g}"
CAND = np.arange(-15, 16)
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
M = 12
D = os.path.join(os.path.dirname(__file__), "..", "data", "cache", "det")


def load(key):
    z, g = np.load(f"{D}/det_{key}.npz"), np.load(f"{D}/gt_{key}.npz")
    return z["kp"], z["score"] >= THR, g["uv"]


def run_pair(tag, ds, bin_, ca, cb, R, t, src, rows, zero, rng):
    for source, (UA, UB, VA, VB) in src.items():
        ms = []
        for m in make_methods(ca, cb, R, t):
            m.prepare(UA, UB); m.valid_l &= VA; m.valid_r &= VB; ms.append(m)
        T = len(UA)
        for d in OFFSETS:
            li, ri = make_clips(T, d, M)
            starts = {N: rng.integers(0, len(li) - N, size=6) for N in (3, 10)}
            for m in ms:
                if d == 0:
                    r = m.residual(li, li)[m.valid_l[li] & m.valid_r[li]]
                    zero.setdefault((ds, source, m.name), []).append(np.abs(r[np.isfinite(r)]))
                c, n = cost_curve(m, li, ri, CAND, kind="median")
                est = estimate_offset(c, CAND)
                rows.append(dict(pair=tag, dataset=ds, bin=bin_, source=source, method=m.name, regime="full",
                                 injected=d, start=-1, estimate=est,
                                 error=np.nan if est is None else abs(est - d), n_truth=int(n[CAND == d][0])))
                for N, ss in starts.items():
                    for a in ss:
                        costs = []
                        for cnd in CAND:
                            gi = li[a + np.arange(N)]; gk = gi + d - cnd
                            ok = (gk >= M + d) & (gk < T)
                            gi, gk = gi[ok], gk[ok]
                            if len(gi) < max(2, N // 2):
                                costs.append(np.nan); continue
                            vis = m.valid_l[gi] & m.valid_r[gk]
                            r = m.residual(gi, gk)[vis]
                            costs.append(robust_cost(r[np.isfinite(r)], "median"))
                        costs = np.array(costs)
                        est = estimate_offset(costs, CAND)
                        rows.append(dict(pair=tag, dataset=ds, bin=bin_, source=source, method=m.name,
                                         regime=f"snippet{N}", injected=d, start=int(a), estimate=est,
                                         error=np.nan if est is None else abs(est - d), n_truth=-1))
    print(tag, flush=True)


rows, zero, derr = [], {}, {}
rng = np.random.default_rng(0)
for p in csv.DictReader(open(f"{RESULTS}/h4d_track_pairs.csv")):
    sub, a, b = p["sub"], p["cam_a"], p["cam_b"]
    ka, kb = (f"h4d__{sub.replace('/', '__')}__{c}" for c in (a, b))
    if not all(os.path.exists(f"{D}/det_{k}.npz") for k in (ka, kb)):
        print("not detected yet:", sub, a, b); continue
    rig = H.load_rig(sub)
    _, X, Cf = H.load_joints(sub)
    (ua, va, ga), (ub, vb, gb) = load(ka), load(kb)
    Cf = Cf[:len(ua)]
    for k, (u, v, g) in {a: (ua, va, ga), b: (ub, vb, gb)}.items():
        e = np.linalg.norm(u - g, axis=-1)
        for j, ty in enumerate(H.COCO17_TYPES * 2):
            derr.setdefault(("h4d", ty), []).append(e[:, j][v[:, j] & np.isfinite(e[:, j])])
    R, t = H.relative_pose(rig[a]["A"], rig[b]["A"])
    ones = np.ones_like(va)
    src = {"detector": (ua, ub, va & Cf, vb & Cf), "gt": (ga, gb, ones & Cf, ones & Cf)}
    run_pair(f"{sub.split('/')[0]} {a}-{b}", "h4d", p["bin"], rig[a]["cam"], rig[b]["cam"], R, t, src, rows, zero, rng)

cam_l, cam_r = cameras("rw")
for seq in ["studio/2023_01_17/S1/seq_3-0-9", "studio/2023_08_23/S9/seq_1-0-0", "studio/2023_08_25/S11/seq_1-1-13"]:
    kl, kr = (f"rw__{seq.replace('/', '__')}__{s}" for s in ("left", "right"))
    if not all(os.path.exists(f"{D}/det_{k}.npz") for k in (kl, kr)):
        print("not detected yet:", seq); continue
    name = [x for x in data.seq_dirs("rw") if x[0] == seq][0][0]
    R, t = load_pose("rw", name, "session")
    (ul, vl, gl), (ur, vr, gr) = load(kl), load(kr)
    for u, v, g in [(ul, vl, gl), (ur, vr, gr)]:
        e = np.linalg.norm(u - g, axis=-1)
        for j, ty in enumerate(data.JOINT_TYPES16):
            derr.setdefault(("rw", ty), []).append(e[:, j][v[:, j] & np.isfinite(e[:, j])])
    ones = np.ones_like(vl)
    run_pair(seq.split("/")[2], "rw", "rig", cam_l, cam_r, R, t,
             {"detector": (ul, ur, vl, vr), "gt": (gl, gr, ones, ones)}, rows, zero, rng)

with open(f"{RESULTS}/stretch/det_offsets{SUF}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

import pandas as pd  # noqa: E402
d = pd.DataFrame(rows); d["exact"] = d.error == 0; d["w1"] = d.error <= 1
out = [f"# Per-frame RTMW keypoints vs projected GT joints (score threshold {THR:g})\n",
       "Exact / within ±1 frame, median cost. h4d = 12 Harmony4D pairs, rw = 3 UnrealEgo-RW sequences.\n",
       "| dataset | source | regime | bin | ray | pinhole | rectify | mean err ray / pinhole / rectify |",
       "|---|---|---|---|---|---|---|---|"]
for (ds, src, reg), g0 in d.groupby(["dataset", "source", "regime"]):
    bins = ["0-45", "45-90", "90-135", "135-180", "all"] if ds == "h4d" else ["all"]
    for b in bins:
        g = g0[(g0.bin == b) | (b == "all")]
        cells = [f"{100 * g[g.method == m].exact.mean():.0f} / {100 * g[g.method == m].w1.mean():.0f} %"
                 for m in ["ray", "pinhole", "rectify"]]
        me = " / ".join(f"{g[g.method == m].error.mean():.2f}" for m in ["ray", "pinhole", "rectify"])
        out.append(f"| {ds} | {src} | {reg} | {b} | " + " | ".join(cells) + f" | {me} |")
out += ["\n## Zero-offset |residual| (px; median / p90)\n"]
for (ds, src, m), v in sorted(zero.items()):
    v = np.concatenate(v)
    out.append(f"- {ds} {src} {m}: {np.median(v):.3g} / {np.percentile(v, 90):.3g} ({len(v)} pairs)")
out += ["\n## Detector distance from projected GT joints, kept detections (px; median / p90; n = detections kept)\n"]
for (ds, ty), v in derr.items():
    v = np.concatenate(v)
    if len(v) == 0:
        out.append(f"- {ds} {ty}: none kept"); continue
    out.append(f"- {ds} {ty}: {np.median(v):.1f} / {np.percentile(v, 90):.1f}  (n = {len(v)})")
txt = "\n".join(out)
open(f"{RESULTS}/stretch/det_summary{SUF}.md", "w").write(txt)
print(txt)

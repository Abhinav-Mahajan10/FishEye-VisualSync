"""Evaluate the three objectives on Harmony4D with CoTracker3 tracks vs projected GT joints.

Per pair (a, b) and injected offset d: camera a uses its tracks seeded at frame 12,
camera b its tracks seeded at frame 12 + d. Observation used if CoTracker marks it visible,
it is inside the image (valid model field) and the GT joint confidence is > 0.
Same clips (T = 300, both clips T - 24 long), candidates ±15, median/Huber costs as before.
The same pairs and frames are also run with the projected GT joints for comparison.
Output: results/stretch/h4d_track_offsets.csv, h4d_track_summary.md
"""
import csv
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import cost_curve, estimate_offset, make_clips  # noqa: E402

CAND = np.arange(-15, 16)
TD = f"{RESULTS}/stretch/h4d_tracks"
rows, terr, zero = [], {}, {}
pairs = list(csv.DictReader(open(f"{RESULTS}/h4d_track_pairs.csv")))
for p in pairs:
    sub, a, b = p["sub"], p["cam_a"], p["cam_b"]
    if not all(os.path.exists(f"{TD}/{sub.replace('/', '__')}__{c}.npz") for c in (a, b)):
        print("not tracked yet:", sub, a, b); continue
    za = np.load(f"{TD}/{sub.replace('/', '__')}__{a}.npz"); zb = np.load(f"{TD}/{sub.replace('/', '__')}__{b}.npz")
    T, M, offs = len(za["frames"]), int(za["max_inject"]), list(za["offsets"])
    rig = H.load_rig(sub)
    _, X, Cf = H.load_joints(sub); X, Cf = X[:T], Cf[:T]
    ca, cb = rig[a]["cam"], rig[b]["cam"]
    gta = ca.project(H.to_camera(rig[a]["A"], X)); gtb = cb.project(H.to_camera(rig[b]["A"], X))
    R, t = H.relative_pose(rig[a]["A"], rig[b]["A"])
    k0 = offs.index(0)
    ua, va = za["tracks"][:, k0], za["vis"][:, k0] > 0.5
    e = np.linalg.norm(ua[M:] - gta[M:], axis=-1)
    for j, ty in enumerate(H.COCO17_TYPES * 2):
        terr.setdefault(ty, []).append(e[:, j][np.isfinite(e[:, j])])
    for k, d in enumerate(offs):
        ub, vb = zb["tracks"][:, k], zb["vis"][:, k] > 0.5
        for source, (UA, UB, VA, VB) in [("cotracker", (ua, ub, va, vb)),
                                         ("gt", (gta, gtb, np.ones_like(va), np.ones_like(vb)))]:
            ms = []
            for m in make_methods(ca, cb, R, t):
                m.prepare(UA, UB)
                m.valid_l = m.valid_l & VA & Cf; m.valid_r = m.valid_r & VB & Cf
                ms.append(m)
            li, ri = make_clips(T, d, M)
            for m in ms:
                if d == 0:
                    r = m.residual(li, li)[m.valid_l[li] & m.valid_r[li]]
                    zero.setdefault((source, m.name, p["bin"]), []).append(np.abs(r[np.isfinite(r)]))
                for kind in ["median", "huber"]:
                    c, n = cost_curve(m, li, ri, CAND, kind=kind)
                    est = estimate_offset(c, CAND)
                    rows.append(dict(sub=sub, cam_a=a, cam_b=b, bin=p["bin"], source=source, method=m.name,
                                     robust=kind, injected=d, estimate=est,
                                     error=np.nan if est is None else abs(est - d), n_truth=int(n[CAND == d][0])))
    print(sub, a, b, flush=True)

with open(f"{RESULTS}/stretch/h4d_track_offsets.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

import pandas as pd  # noqa: E402
d = pd.DataFrame(rows); d["exact"] = d.error == 0; d["w1"] = d.error <= 1
out = ["# Harmony4D with CoTracker3 tracks (12 pairs, 3 subsequences, 300 frames, 13 offsets)\n",
       "| source | cost | bin | ray exact / ±1 | pinhole exact / ±1 | rectify exact / ±1 |", "|---|---|---|---|---|---|"]
for (src, rb), g0 in d.groupby(["source", "robust"]):
    for b in ["0-45", "45-90", "90-135", "135-180", "all"]:
        g = g0[(g0.bin == b) | (b == "all")]
        cells = [f"{100 * g[g.method == m].exact.mean():.0f} % / {100 * g[g.method == m].w1.mean():.0f} %"
                 for m in ["ray", "pinhole", "rectify"]]
        out.append(f"| {src} | {rb} | {b} | " + " | ".join(cells) + " |")
out += ["\n## Zero-offset |residual| (px, 4K pixels; median / p90), all pairs pooled\n"]
for src in ["gt", "cotracker"]:
    for m in ["ray", "pinhole", "rectify"]:
        v = np.concatenate([np.concatenate(x) for (s, mm, _), x in zero.items() if s == src and mm == m])
        out.append(f"- {src} {m}: {np.median(v):.3g} / {np.percentile(v, 90):.3g}  ({len(v)} pairs)")
out += ["\n## CoTracker3 track distance from projected GT joints (4K px; median / p90)\n"]
for ty, v in terr.items():
    v = np.concatenate(v)
    out.append(f"- {ty}: {np.median(v):.1f} / {np.percentile(v, 90):.1f}")
txt = "\n".join(out)
open(f"{RESULTS}/stretch/h4d_track_summary.md", "w").write(txt)
print(txt)

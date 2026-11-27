"""Stretch goal evaluation: rerun the comparison with CoTracker3-predicted tracks.

For injected offset d we use the left tracks seeded at frame 12 and the right tracks
seeded at frame 12 + d (see 08_cotracker.py), so every clip is tracked from its own
first frame. An observation is used if it is inside the fisheye image and CoTracker
marks it visible. Same clips, candidates and costs as 02_offsets.py, plus the
10-frame-snippet regime of 05_hard.py.
"""
import csv
import glob
import os

import numpy as np

from common import RESULTS, cameras, data, load_pose
from fisheye_sync.methods import make_methods
from fisheye_sync.search import cost_curve, estimate_offset, make_clips, robust_cost

CAND = np.arange(-15, 16)
cam_l, cam_r = cameras("rw")
rows, hard_rows, zero, track_err = [], [], {}, {}
for f in sorted(glob.glob(f"{RESULTS}/stretch/tracks_*.npz")):
    z = np.load(f)
    seq = os.path.basename(f)[7:-4].replace("__", "/")
    name, path = [x for x in data.seq_dirs("rw") if x[0] == seq][0]
    s = data.load_sequence("rw", name, path)
    idx, types = data.select_joints(s, "rw", "16")
    T, M = len(s["frame_ids"]), int(z["max_inject"])
    R, t = load_pose("rw", name, "session")
    offsets = list(z["offsets"])
    uv_l, vis_l = z["tracks_left"][:, 0], z["vis_left"][:, 0] > 0.5
    # tracking error vs GT 2D (GT = projected mocap joint centre, not a surface point)
    gt_l = s["uv_l"][:, idx]
    e = np.linalg.norm(uv_l[M:] - gt_l[M:], axis=-1)
    for j, ty in enumerate(types):
        track_err.setdefault(ty, []).append(e[:, j])
    for k, d in enumerate(offsets):
        uv_r, vis_r = z["tracks_right"][:, k], z["vis_right"][:, k] > 0.5
        methods = []
        for m in make_methods(cam_l, cam_r, R, t):
            m.prepare(uv_l, uv_r)
            m.valid_l = m.valid_l & vis_l
            m.valid_r = m.valid_r & vis_r
            methods.append(m)
        li, ri = make_clips(T, d, M)
        for m in methods:
            if d == 0:
                g = li
                r = m.residual(g, g)[m.valid_l[g] & m.valid_r[g]]
                zero.setdefault(m.name, []).append(np.abs(r[np.isfinite(r)]))
            for kind in ["median", "huber"]:
                c, n = cost_curve(m, li, ri, CAND, kind=kind)
                est = estimate_offset(c, CAND)
                rows.append(dict(seq=seq, method=m.name, robust=kind, injected=d, estimate=est,
                                 error=abs(est - d), n_obs_at_truth=int(n[CAND == d][0])))
        # 10-frame snippet vs whole stream; right tracks for offset d exist from frame M + d
        if d != 0 and abs(d) in (1, 3, 8):
            ang_l = np.degrees(np.arccos(np.clip(cam_l.unproject(uv_l)[..., 2], -1, 1)))
            ang_r = np.degrees(np.arccos(np.clip(cam_r.unproject(uv_r)[..., 2], -1, 1)))
            rng = np.random.default_rng(abs(d))
            lo, hi = M + 15, T - 15 - abs(d) - 10
            for a in rng.integers(lo, hi, size=8):
                for m in methods:
                    for subset in ["all", "peripheral"]:
                        costs = []
                        for c in CAND:
                            gi = a + np.arange(10); gk = gi + d - c
                            ok = (gk >= M + d) & (gk < T)
                            gi, gk = gi[ok], gk[ok]
                            vis = m.valid_l[gi] & m.valid_r[gk]
                            if subset == "peripheral":
                                vis &= (ang_l[gi] > 60) & (ang_r[gk] > 60)
                            r = m.residual(gi, gk)[vis]
                            costs.append(robust_cost(r[np.isfinite(r)], "median"))
                        costs = np.array(costs)
                        est = None if np.all(~np.isfinite(costs)) else int(CAND[np.nanargmin(costs)])
                        hard_rows.append(dict(seq=seq, method=m.name, subset=subset, injected=d,
                                              start=int(a), estimate=est,
                                              error=np.nan if est is None else abs(est - d)))
    print(seq, "done", flush=True)

for fn, rr in [("stretch_offsets.csv", rows), ("stretch_hard.csv", hard_rows)]:
    with open(f"{RESULTS}/stretch/{fn}", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rr[0].keys()))
        w.writeheader(); w.writerows(rr)

out = ["# Stretch goal: CoTracker3 tracks on UnrealEgo-RW video\n"]
out.append("## Zero-offset residuals with predicted tracks (|res| px; median / p90 / p99)\n")
for k, v in zero.items():
    v = np.concatenate(v)
    out.append(f"- {k}: {len(v)} pairs, " + " / ".join(f"{np.percentile(v, q):.3g}" for q in (50, 90, 99)))
out.append("\n## Distance of predicted left tracks from the GT 2D joints (px, median / p90)\n")
out.append("GT 2D is the projected mocap joint centre, so part of this is the seed surface point "
           "differing from the joint centre.\n")
for ty, v in track_err.items():
    v = np.concatenate(v)
    out.append(f"- {ty}: {np.median(v):.1f} / {np.percentile(v, 90):.1f}")
txt = "\n".join(out)
open(f"{RESULTS}/stretch/summary.md", "w").write(txt)
print(txt)

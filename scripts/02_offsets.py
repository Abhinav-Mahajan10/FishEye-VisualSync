"""Offset recovery experiment: all selected sequences x injected offsets x methods.

For an injected offset d, both clips have length N = T - 2*MAX_INJECT; the left clip
starts at frame MAX_INJECT and the right clip d frames later. Candidates are
integer offsets in [-SEARCH, SEARCH]. Outputs results/offsets_<ds>.csv and the
cost curves in results/curves_<ds>.npz.
"""
import argparse
import csv
import json

import numpy as np

from common import RESULTS, cameras, data, load_pose, selection_path
from fisheye_sync.methods import make_methods
from fisheye_sync.search import cost_curve, estimate_offset, make_clips

ap = argparse.ArgumentParser()
ap.add_argument("--offsets", default="0,1,-1,2,-2,3,-3,5,-5,8,-8,12,-12")
ap.add_argument("--search", type=int, default=15)
ap.add_argument("--huber_delta", type=float, default=2.0)
args = ap.parse_args()

OFFSETS = [int(x) for x in args.offsets.split(",")]
MAX_INJECT = max(abs(d) for d in OFFSETS)
CAND = np.arange(-args.search, args.search + 1)

for ds in ["ue2", "rw"]:
    cam_l, cam_r = cameras(ds)
    sel = json.load(open(selection_path(ds)))["selected"]
    seqs = [(n, p) for n, p in data.seq_dirs(ds) if n in sel]
    configs = [("16", "session")]
    if ds == "ue2":
        configs.append(("all", "session"))
    else:
        configs.append(("16", "pooled"))
    rows, curves = [], {}
    for name, path in seqs:
        s = data.load_sequence(ds, name, path)
        T = len(s["frame_ids"])
        for joint_set, pose_mode in configs:
            idx, _ = data.select_joints(s, ds, joint_set)
            R, t = load_pose(ds, name, pose_mode)
            methods = [m.prepare(s["uv_l"][:, idx], s["uv_r"][:, idx])
                       for m in make_methods(cam_l, cam_r, R, t)]
            for d in OFFSETS:
                li, ri = make_clips(T, d, MAX_INJECT)
                for m in methods:
                    for kind in ["median", "huber"]:
                        c, n = cost_curve(m, li, ri, CAND, kind=kind, huber_delta=args.huber_delta)
                        est = estimate_offset(c, CAND)
                        rows.append(dict(dataset=ds, seq=name, T=T, joints=joint_set, pose=pose_mode,
                                         method=m.name, robust=kind, injected=d, estimate=est,
                                         error=abs(est - d), n_obs_at_truth=int(n[CAND == d][0])))
                        curves[f"{name}|{joint_set}|{pose_mode}|{m.name}|{kind}|{d}"] = c
        print(ds, name, "done", flush=True)
    with open(f"{RESULTS}/offsets_{ds}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    np.savez_compressed(f"{RESULTS}/curves_{ds}.npz", candidates=CAND,
                        keys=np.array(list(curves.keys())), costs=np.array(list(curves.values())))

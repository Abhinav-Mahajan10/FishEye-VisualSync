"""Pick test sequences with lots of limb motion ACROSS the epipolar planes.

For a (near-)parallel stereo rig every epipolar plane contains the baseline, so a
joint moving along the baseline gives no timing signal. We therefore score each
sequence by how fast the hands/feet/toes rotate around the baseline axis
(epipolar-plane angle phi, degrees per frame), using visible observations only.

The rig pose used here is a rough fit on all test sequences, only for scoring;
the pose used for evaluation is refit on the non-selected sequences (00_gates.py).
"""
import argparse
import json

import numpy as np

from common import cameras, data, fit_pose, selection_path

ap = argparse.ArgumentParser()
ap.add_argument("--n_ue2", type=int, default=25)
ap.add_argument("--n_rw", type=int, default=8)
ap.add_argument("--min_len", type=int, default=64)   # 2*12 (max injected) + 40-frame clips
args = ap.parse_args()


def plane_angle(b, t):
    t = t / np.linalg.norm(t)
    e1 = np.cross(t, [0, 0, 1.0]); e1 /= np.linalg.norm(e1)
    e2 = np.cross(t, e1)
    return np.degrees(np.arctan2(b @ e2, b @ e1))


for ds, n_pick in [("ue2", args.n_ue2), ("rw", args.n_rw)]:
    seqs = data.seq_dirs(ds)
    R, t, _, _ = fit_pose(ds, seqs)
    cam_l, cam_r = cameras(ds)
    rows = []
    for name, path in seqs:
        s = data.load_sequence(ds, name, path)
        T = len(s["frame_ids"])
        if T < args.min_len:
            continue
        idx, types = data.select_joints(s, ds, "16")
        limb = np.array([ty in data.LIMB_END_TYPES for ty in types])
        uvl, uvr = s["uv_l"][:, idx][:, limb], s["uv_r"][:, idx][:, limb]
        vis = cam_l.in_image(uvl) & cam_r.in_image(uvr)
        phi = plane_angle(cam_l.unproject(uvl), t)
        dphi = np.abs(np.diff(phi, axis=0))
        dphi = np.minimum(dphi, 360 - dphi)
        v2 = vis[1:] & vis[:-1]
        score = float(dphi[v2].mean()) if v2.any() else 0.0
        rows.append(dict(name=name, T=T, score=score, vis_frac=float(vis.mean())))
    rows.sort(key=lambda r: -r["score"])
    # require the limb ends to be visible most of the time
    good = [r for r in rows if r["vis_frac"] >= 0.6]
    # cap per group (environment for UnrealEgo2, date/subject for RW) for diversity
    cap = {"ue2": 5, "rw": 3}[ds]
    gkey = (lambda n: n.split("/")[0]) if ds == "ue2" else (lambda n: "/".join(n.split("/")[1:3]))
    pick, used = [], {}
    for r in good:
        g = gkey(r["name"])
        if used.get(g, 0) < cap:
            pick.append(r); used[g] = used.get(g, 0) + 1
        if len(pick) == n_pick:
            break
    print(f"== {ds}: {len(rows)} sequences with T >= {args.min_len}, {len(good)} with vis >= 0.6")
    for r in pick:
        print(f"  {r['score']:.3f} deg/frame  T={r['T']:4d}  vis={r['vis_frac']:.2f}  {r['name']}")
    json.dump(dict(selected=[r["name"] for r in pick], candidates=rows,
                   min_len=args.min_len), open(selection_path(ds), "w"), indent=1)

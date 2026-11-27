"""Fraction of joint observations that single-view perspective rectification discards.

Counted over the selected sequences, all frames. An observation is one joint in one
view in one frame that lies inside the fisheye image; it is dropped if it falls
outside the virtual perspective view (or behind its image plane). 'pairs' counts
left/right correspondences, which need both views kept. Also sweeps the FOV.
"""
import json
from collections import defaultdict

import numpy as np

from common import RESULTS, cameras, data, selection_path
from fisheye_sync.cameras import perspective_for_fov

FOVS = [90, 120, 150]
MAIN_FOV = 120
out = ["# Observations discarded by perspective rectification\n",
       "Counted over the selected sequences (all frames). Base = observations inside the fisheye "
       "image. A pair needs the joint kept in both views.\n"]
for ds, joint_set in [("ue2", "16"), ("ue2", "all"), ("rw", "16")]:
    cam_l, cam_r = cameras(ds)
    sel = json.load(open(selection_path(ds)))["selected"]
    seqs = [(n, p) for n, p in data.seq_dirs(ds) if n in sel]
    tot = defaultdict(lambda: np.zeros(2 + 2 * len(FOVS)))   # [obs, pairs, (obs_kept, pair_kept) per fov]
    theta = defaultdict(list)
    for name, path in seqs:
        s = data.load_sequence(ds, name, path)
        idx, types = data.select_joints(s, ds, joint_set)
        uvl, uvr = s["uv_l"][:, idx], s["uv_r"][:, idx]
        vl, vr = cam_l.in_image(uvl), cam_r.in_image(uvr)
        bl, br = cam_l.unproject(uvl), cam_r.unproject(uvr)
        for f_i, fov in enumerate(FOVS):
            P = perspective_for_fov(fov, 1024)
            kl = vl & P.in_image(P.project(bl)); kr = vr & P.in_image(P.project(br))
            for j, ty in enumerate(types):
                tot[ty][2 + 2 * f_i] += kl[:, j].sum() + kr[:, j].sum()
                tot[ty][3 + 2 * f_i] += (kl[:, j] & kr[:, j]).sum()
        for j, ty in enumerate(types):
            tot[ty][0] += vl[:, j].sum() + vr[:, j].sum()
            tot[ty][1] += (vl[:, j] & vr[:, j]).sum()
            ang = np.degrees(np.arccos(np.clip(bl[:, j, 2], -1, 1)))[vl[:, j]]
            theta[ty].append(ang)
    order = ["head", "neck", "torso", "shoulder", "elbow", "hand", "finger", "hip", "knee", "foot", "toe"]
    types_present = [t for t in order if t in tot]
    out.append(f"\n## {ds}, {'16 benchmark joints' if joint_set == '16' else 'all 87 joints'} "
               f"({len(seqs)} sequences)\n")
    hdr = "| joint type | fisheye obs | median off-axis angle (deg) | " + \
          " | ".join(f"dropped @{f}° obs / pairs" for f in FOVS) + " |"
    out.append(hdr)
    out.append("|" + "---|" * (3 + len(FOVS)))
    allv = np.zeros_like(next(iter(tot.values())))
    for ty in types_present:
        v = tot[ty]; allv += v
        cells = [f"{100 * (1 - v[2 + 2 * k] / v[0]):.1f} % / {100 * (1 - v[3 + 2 * k] / v[1]):.1f} %"
                 for k in range(len(FOVS))]
        out.append(f"| {ty} | {int(v[0])} | {np.median(np.concatenate(theta[ty])):.1f} | " + " | ".join(cells) + " |")
    cells = [f"**{100 * (1 - allv[2 + 2 * k] / allv[0]):.1f} % / {100 * (1 - allv[3 + 2 * k] / allv[1]):.1f} %**"
             for k in range(len(FOVS))]
    out.append(f"| **all** | {int(allv[0])} | | " + " | ".join(cells) + " |")
txt = "\n".join(out)
open(f"{RESULTS}/rectification_drops.md", "w").write(txt)
print(txt)

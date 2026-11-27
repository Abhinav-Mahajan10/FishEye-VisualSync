"""Pinhole bias vs off-axis angle: |pinhole residual| at the true pairing compared with the
timing signal (|ray residual| when the right view is shifted by one frame), per angle band."""
import json
import numpy as np
from common import RESULTS, cameras, data, load_pose, selection_path
from fisheye_sync.methods import make_methods

BANDS = [(0, 30), (30, 45), (45, 60), (60, 70), (70, 80)]
out = ["# Pinhole bias vs timing signal, by off-axis angle (16 joints, selected sequences)\n",
       "bias = median |pinhole residual| at the true pairing; signal = median |ray residual| "
       "with a one-frame shift; also the pinhole residual with a one-frame shift.\n",
       "| dataset | band (max of both views) | pairs | pinhole bias (px) | ray @ truth (px) | ray @ ±1 frame (px) | pinhole @ ±1 frame (px) | signal / bias |",
       "|---|---|---|---|---|---|---|---|"]
for ds in ["ue2", "rw"]:
    cam_l, cam_r = cameras(ds)
    sel = json.load(open(selection_path(ds)))["selected"]
    acc = {b: [[], [], [], []] for b in BANDS}
    for name, path in [(n, p) for n, p in data.seq_dirs(ds) if n in sel]:
        s = data.load_sequence(ds, name, path); idx, _ = data.select_joints(s, ds, "16")
        R, t = load_pose(ds, name, "session")
        uvl, uvr = s["uv_l"][:, idx], s["uv_r"][:, idx]
        al = np.degrees(np.arccos(np.clip(cam_l.unproject(uvl)[..., 2], -1, 1)))
        ar = np.degrees(np.arccos(np.clip(cam_r.unproject(uvr)[..., 2], -1, 1)))
        ray, pin, _ = [m.prepare(uvl, uvr) for m in make_methods(cam_l, cam_r, R, t)]
        T = len(s["frame_ids"]); i = np.arange(1, T - 1)
        for b in BANDS:
            for sh, slot_r, slot_p in [(0, 1, 0), (1, 2, 3), (-1, 2, 3)]:
                k = i + sh
                v = ray.valid_l[i] & ray.valid_r[k]
                mx = np.maximum(al[i], ar[k]); v &= (mx >= b[0]) & (mx < b[1])
                acc[b][slot_r].append(np.abs(ray.residual(i, k)[v]))
                if sh == 0:
                    acc[b][0].append(np.abs(pin.residual(i, k)[v]))
                else:
                    acc[b][3].append(np.abs(pin.residual(i, k)[v]))
    for b in BANDS:
        a = [np.concatenate(x) for x in acc[b]]
        if len(a[0]) == 0:
            continue
        bias, rt, sig, ps = (np.median(x) for x in a)
        out.append(f"| {ds} | {b[0]}-{b[1]}° | {len(a[0])} | {bias:.2f} | {rt:.4f} | {sig:.2f} | {ps:.2f} | {sig / bias:.1f} |")
txt = "\n".join(out); open(f"{RESULTS}/stress_bias.md", "w").write(txt); print(txt)

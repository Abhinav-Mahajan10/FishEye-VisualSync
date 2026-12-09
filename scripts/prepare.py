"""Sequence selection, rig pose and calibration checks for UnrealEgo2 and UnrealEgo-RW.

Selection: a joint moving within its epipolar plane carries no timing signal, and every epipolar plane
contains the baseline. Sequences (at least 64 frames, limb ends visible in at least 60 % of the frames)
are therefore ranked by how fast the hands, feet and toes rotate about the baseline, with a cap per
environment (UnrealEgo2) or capture subject (RW). Neither dataset ships the stereo extrinsics; we fit
X_r = R X_l + t to the provided camera-frame joints of the sequences not selected, one pose per
calibration session. Output: results/sequences.json, rig_poses.json, checks.md
"""
import json
import os
import sys

import numpy as np
from numpy.polynomial import polynomial as P
from scipy.spatial.transform import Rotation

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import unrealego as U  # noqa: E402
from fisheye_sync.cameras import OpenCVFisheyeCamera  # noqa: E402
from fisheye_sync.geometry import kabsch  # noqa: E402

PICK = {"ue2": (25, 5), "rw": (12, 4)}                  # sequences, cap per environment / subject
LIMB_ENDS = np.isin(U.JOINT_TYPES, ["hand", "foot", "toe"])


def fit(seqs):
    P_l, P_r = np.concatenate([s["P_l"] for s in seqs]), np.concatenate([s["P_r"] for s in seqs])
    ok = np.isfinite(P_l).all(-1) & np.isfinite(P_r).all(-1)
    return kabsch(P_l[ok], P_r[ok])


def degrees(a, b):
    return np.degrees(np.arccos(np.clip(np.sum(a * b, -1), -1, 1)))


def stat(a):
    return " / ".join(f"{np.nanpercentile(np.concatenate(a), q):.2g}" for q in (50, 99))


selection, poses, out = {}, {}, ["# Calibration checks\n"]
for ds in ["ue2", "rw"]:
    cam_l, cam_r = U.cameras(ds)
    names = U.test_sequences(ds)
    seqs = {n: U.load(ds, n) for n in names}

    _, t, _ = fit(seqs.values())                        # rough pose, only to rank the sequences
    t = t / np.linalg.norm(t)
    e1 = np.cross(t, [0, 0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(t, e1)
    scores = []
    for n, s in seqs.items():
        uv_l, uv_r = s["uv_l"][:, LIMB_ENDS], s["uv_r"][:, LIMB_ENDS]
        vis = cam_l.in_image(uv_l) & cam_r.in_image(uv_r)
        if len(uv_l) < 64 or vis.mean() < 0.6:
            continue
        b = cam_l.unproject(uv_l)
        phi = np.degrees(np.arctan2(b @ e2, b @ e1))     # angle of the epipolar plane through b
        dphi = np.abs(np.diff(phi, axis=0))
        scores.append((np.minimum(dphi, 360 - dphi)[vis[1:] & vis[:-1]].mean(), n))
    n_pick, cap = PICK[ds]
    group = (lambda n: n.split("/")[0]) if ds == "ue2" else (lambda n: U.session(ds, n))
    pick = []
    for _, n in sorted(scores, reverse=True):
        if len(pick) < n_pick and sum(group(p) == group(n) for p in pick) < cap:
            pick.append(n)
    selection[ds] = pick

    poses[ds] = {}
    out.append(f"\n## {ds}: {len(names)} test sequences, {len(scores)} eligible, {len(pick)} selected\n")
    for key in sorted({U.session(ds, n) for n in names}):
        held = [n for n in names if U.session(ds, n) == key and n not in pick]
        R, t, res = fit([seqs[n] for n in held])
        poses[ds][key] = dict(R=R.tolist(), t=t.tolist())
        out.append(f"- rig pose `{key}` from {len(held)} held-out sequences: rotation "
                   f"{np.degrees(Rotation.from_matrix(R).magnitude()):.4f}°, t = {np.round(t, 4).tolist()} cm, "
                   f"max residual {res.max():.1e} cm")

    # Which lens model generated the 2D joints, and how exact the inverse is.
    err_s, err_kb, ang_exact, ang_c2w = [], [], [], []
    for cam, calib, side in zip((cam_l, cam_r), U.CALIB[ds], "lr"):
        c = json.load(open(f"{U.DATA}/calib/fisheye_calib_{calib}_opencv.json"))
        kb = OpenCVFisheyeCamera(*np.array(c["K"])[[0, 1, 0, 1], [0, 1, 2, 2]], np.ravel(c["D"]), *c["size"])
        Pc = np.concatenate([s[f"P_{side}"] for s in seqs.values()])
        uv = np.concatenate([s[f"uv_{side}"] for s in seqs.values()])
        vis = cam.in_image(uv)
        Pc, uv = Pc[vis], uv[vis]
        err_s.append(np.linalg.norm(cam.project(Pc) - uv, axis=-1))
        err_kb.append(np.linalg.norm(kb.project(Pc) - uv, axis=-1))
        d = Pc / np.linalg.norm(Pc, axis=-1, keepdims=True)
        ang_exact.append(degrees(cam.unproject(uv), d))
        xy = (uv - [cam.xc, cam.yc]) @ np.linalg.inv(cam.A).T          # the provided C2W polynomial alone
        b = np.concatenate([xy, -P.polyval(np.linalg.norm(xy, axis=-1), cam.c2w)[:, None]], -1)
        ang_c2w.append(degrees(b / np.linalg.norm(b, axis=-1, keepdims=True), d))
    out += [f"- provided 3D joints projected vs provided 2D joints (px, median / p99): Scaramuzza {stat(err_s)}, "
            f"OpenCV fisheye {stat(err_kb)}",
            f"- unprojection vs provided 3D direction (°, median / p99): exact inverse {stat(ang_exact)}, "
            f"provided C2W polynomial {stat(ang_c2w)}"]

json.dump(selection, open(f"{U.RESULTS}/sequences.json", "w"), indent=1)
json.dump(poses, open(f"{U.RESULTS}/rig_poses.json", "w"), indent=1)
open(f"{U.RESULTS}/checks.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))

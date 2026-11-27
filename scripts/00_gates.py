"""Sanity gates, run before any offset experiment.

G1  Which camera model generated the 2D joints: project the provided camera-frame
    3D joints with each model and compare with the provided 2D joints.
G2  Unprojection: angle between unproject(2D joint) and the provided 3D direction
    (exact Newton inverse vs the dataset's approximate C2W polynomial).
G3  Rig pose: Kabsch fit X_r = R X_l + t on the provided 3D joints of the
    NON-selected test sequences; per-sequence stability; for UnrealEgo2 compare
    with the per-frame camera poses stored in the JSON.
G4  Zero-offset residuals of all three methods on the selected sequences.
Writes results/pose_<ds>.json and results/gates.md.
"""
import json

import numpy as np

from common import RESULTS, cameras, data, fit_pose, load_pose, pose_path, rot_angle_deg, selection_path, session_key
from fisheye_sync.cameras import KannalaBrandtCamera
from fisheye_sync.geometry import kabsch
from fisheye_sync.methods import make_methods

out = ["# Sanity gates\n"]


def pct(a, qs=(50, 95, 99, 100)):
    a = np.asarray(a)
    return " / ".join(f"{np.percentile(a, q):.4g}" for q in qs)


def ue2_world_pose(s):
    """Left->right transform from the stored UE4 camera poses (UE4: x fwd, y right, z up,
    rot = (pitch, yaw, roll) degrees). Only checks rotation equality + baseline length,
    because the UE4->OpenCV axis mapping of these fields is not documented."""
    rot_same = np.abs(s["cam_l_rot"] - s["cam_r_rot"]).max()
    base = np.linalg.norm(s["cam_l_trans"] - s["cam_r_trans"], axis=1)
    return rot_same, base


for ds in ["ue2", "rw"]:
    cam_l, cam_r = cameras(ds)
    all_seqs = data.seq_dirs(ds)
    sel_names = json.load(open(selection_path(ds)))["selected"]
    sel = [(n, p) for n, p in all_seqs if n in sel_names]
    held = [(n, p) for n, p in all_seqs if n not in sel_names]
    out.append(f"\n## {ds}  ({len(all_seqs)} test sequences on disk, {len(sel)} selected, "
               f"{len(held)} held out for the pose fit)\n")

    # ---------------- G1 / G2 over all sequences, all joints --------------
    calib_dir = data.ROOT + "/calib/"
    if ds == "ue2":
        kb_l = kb_r = KannalaBrandtCamera(calib_dir + "fisheye_calib_unrealego_opencv.json")
    else:
        kb_l = KannalaBrandtCamera(calib_dir + "fisheye_calib_unrealego_rw_left_opencv.json")
        kb_r = KannalaBrandtCamera(calib_dir + "fisheye_calib_unrealego_rw_right_opencv.json")
    e_s, e_kb, a_exact, a_c2w, n_vis, n_all = [], [], [], [], 0, 0
    for name, path in all_seqs:
        s = data.load_sequence(ds, name, path)
        for side, cam, kb in [("l", cam_l, kb_l), ("r", cam_r, kb_r)]:
            P, uv = s[f"P_{side}"].reshape(-1, 3), s[f"uv_{side}"].reshape(-1, 2)
            vis = cam.in_image(uv)
            n_vis += vis.sum(); n_all += len(vis)
            e_s.append(np.linalg.norm(cam.project(P) - uv, axis=1)[vis])
            e_kb.append(np.linalg.norm(kb.project(P) - uv, axis=1)[vis])
            d = P / np.linalg.norm(P, axis=1, keepdims=True)
            a_exact.append(np.degrees(np.arccos(np.clip(np.sum(cam.unproject(uv) * d, 1), -1, 1)))[vis])
            a_c2w.append(np.degrees(np.arccos(np.clip(np.sum(cam.unproject_c2w(uv) * d, 1), -1, 1)))[vis])
    e_s, e_kb = np.concatenate(e_s), np.concatenate(e_kb)
    a_exact, a_c2w = np.concatenate(a_exact), np.concatenate(a_c2w)
    out.append(f"Visible observations (inside sensor and image circle): {n_vis}/{n_all} "
               f"({100 * n_vis / n_all:.1f} %). All gates below use visible observations only.\n")
    out.append("**G1 projection of provided 3D joints vs provided 2D joints** "
               "(px; median / p95 / p99 / max)\n")
    out.append(f"- Scaramuzza (our implementation): {pct(e_s)}")
    out.append(f"- OpenCV fisheye / Kannala-Brandt (provided K, D): {pct(e_kb)}\n")
    out.append("**G2 unprojection vs provided 3D direction** (degrees; median / p95 / p99 / max)\n")
    out.append(f"- exact inverse (Newton on polynomialW2C): {pct(a_exact)}")
    out.append(f"- provided polynomialC2W only: {pct(a_c2w)}\n")

    # ---------------- G3 rig pose ------------------------------------------
    out.append("**G3 rig pose (X_right = R X_left + t, cm) from provided camera-frame 3D joints, "
               "fit on held-out (non-selected) sequences**\n")
    R, t, resid, n = fit_pose(ds, held)
    pose = dict(pooled=dict(R=R.tolist(), t=t.tolist(), n_points=int(n),
                            resid_max_cm=float(resid.max())), sessions={})
    out.append(f"- pooled over all held-out sequences: rotation {rot_angle_deg(R):.4f} deg, "
               f"t = {np.round(t, 4).tolist()} (|t| = {np.linalg.norm(t):.4f} cm), {n} points, "
               f"residual cm median / p95 / max: {pct(resid, (50, 95, 100))}")
    for key in sorted(set(session_key(ds, nm) for nm, _ in all_seqs)):
        h = [(nm, p) for nm, p in held if session_key(ds, nm) == key]
        Rs, ts, rs, ns = fit_pose(ds, h)
        per = []
        for nm, p in h:
            Ri, ti, _, _ = fit_pose(ds, [(nm, p)])
            per.append((rot_angle_deg(Ri.T @ Rs), np.linalg.norm(ti - ts)))
        per = np.array(per)
        pose["sessions"][key] = dict(R=Rs.tolist(), t=ts.tolist(), n_points=int(ns),
                                     fit_on=[nm for nm, _ in h], resid_max_cm=float(rs.max()))
        out.append(f"- session `{key}` ({len(h)} held-out seqs): rotation {rot_angle_deg(Rs):.4f} deg "
                   f"(vs pooled {rot_angle_deg(R.T @ Rs):.3f} deg), t = {np.round(ts, 4).tolist()}, "
                   f"residual max {rs.max():.2e} cm; per-seq refits differ by <= {per[:, 0].max():.1e} deg, "
                   f"<= {per[:, 1].max():.1e} cm")
    json.dump(pose, open(pose_path(ds), "w"), indent=1)
    if ds == "ue2":
        rs, bl = [], []
        for name, path in all_seqs:
            r_, b_ = ue2_world_pose(data.load_sequence(ds, name, path)); rs.append(r_); bl.append(b_)
        bl = np.concatenate(bl)
        out.append(f"- JSON camera poses: max |rot_left - rot_right| = {max(rs):.2e} deg; "
                   f"|trans_left - trans_right| = {bl.min():.4f}..{bl.max():.4f} cm")
    out.append("")

    # ---------------- G4 zero-offset residuals -----------------------------
    out.append("**G4 zero-offset residuals on the selected sequences** "
               "(|residual| px over visible pairs, 16 joints; median / p95 / p99 / max)\n")
    out.append("| method | kept pairs | \\|res\\| px |")
    out.append("|---|---|---|")
    modes = ["session"] if ds == "ue2" else ["session", "pooled"]
    agg = {(m, md): [] for md in modes for m in ["ray", "pinhole", "rectify"]}
    for name, path in sel:
        s = data.load_sequence(ds, name, path)
        idx, _ = data.select_joints(s, ds, "16")
        for md in modes:
          Rm, tm = load_pose(ds, name, md)
          for m in make_methods(cam_l, cam_r, Rm, tm):
            m.prepare(s["uv_l"][:, idx], s["uv_r"][:, idx])
            i = np.arange(len(s["frame_ids"]))
            r = m.residual(i, i)[m.valid_l & m.valid_r]
            agg[(m.name, md)].append(np.abs(r))
    for (k, md), v in agg.items():
        v = np.concatenate(v)
        label = k if ds == "ue2" else f"{k} ({md} pose)"
        out.append(f"| {label} | {len(v)} | {pct(v)} |")
    if ds == "rw":
        dl = []
        for name, path in all_seqs:
            s = data.load_sequence(ds, name, path)
            dl.append(np.unique(s["ego_l"] - s["ego_r"]))
        out.append(f"\nRW raw video frame index difference (ego_frame_left - ego_frame_right) "
                   f"over all test sequences: {sorted(set(np.concatenate(dl).tolist()))}")
    out.append("")

txt = "\n".join(out)
open(f"{RESULTS}/gates.md", "w").write(txt)
print(txt)

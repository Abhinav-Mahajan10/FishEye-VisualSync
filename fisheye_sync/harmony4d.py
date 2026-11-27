"""Harmony4D (NeurIPS 2024) exo GoPro rig: calibration, camera poses, 3D joints.

Conventions follow the authors' EgoHumans/Harmony4D code (lib/datasets/exo_camera.py):
  world = aria01 coordinates (metres); X_colmap = T_colmap<-aria01 @ X (similarity, scale ~1.8);
  X_cam = R_c X_colmap + t_c with (R_c, t_c) from COLMAP images.txt (world-to-camera,
  quaternion QW QX QY QZ); intrinsics OPENCV_FISHEYE (fx fy cx cy k1 k2 k3 k4).
The exo cameras are static (repeated COLMAP registrations agree to < 0.01 deg); we use
the median over registrations. 3D joints: COCO-17 per person, (x, y, z, conf).
"""
import glob
import os
import pickle

import numpy as np
from scipy.spatial.transform import Rotation

from .cameras import OpenCVFisheyeCamera

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "h4d"))
COCO17 = ["nose", "left_eye", "right_eye", "left_ear", "right_ear", "left_shoulder", "right_shoulder",
          "left_elbow", "right_elbow", "left_wrist", "right_wrist", "left_hip", "right_hip",
          "left_knee", "right_knee", "left_ankle", "right_ankle"]
COCO17_TYPES = ["head"] * 5 + ["shoulder"] * 2 + ["elbow"] * 2 + ["hand"] * 2 + ["hip"] * 2 + \
               ["knee"] * 2 + ["foot"] * 2


# Sequences whose aria->colmap transform was verified by overlaying the projected 3D joints
# on the exo frames (results/stretch/h4d_check_*.jpg, h4d_overlay_cam05.jpg). For 05_sword2 and
# 15_mma4 the provided transform puts the joints off the people (h4d_check_sword2.jpg), so
# they are excluded.
VERIFIED = ("01_hugging", "06_sword3", "08_ballroom2")


def subsequences():
    """Subsequences with calibration, aria->colmap transform and 3D poses. The test zips
    03_grappling2 and 16_mma5 ship no colmap_from_aria_transforms.pkl, so their poses cannot
    be placed in the camera frame (identity is visibly wrong) and they are skipped."""
    out = []
    for d in sorted(glob.glob(os.path.join(ROOT, "*", "*"))):
        if os.path.exists(os.path.join(d, "colmap/workplace/images_exo.txt")) and \
                os.path.exists(os.path.join(d, "colmap/workplace/colmap_from_aria_transforms.pkl")) and \
                glob.glob(os.path.join(d, "processed_data/poses3d/*.npy")):
            rel = os.path.relpath(d, ROOT)
            if rel.split("/")[0] in VERIFIED:
                out.append(rel)
    return out


def load_rig(sub):
    d = os.path.join(ROOT, sub, "colmap/workplace")
    intr = {}
    for l in open(os.path.join(d, "cameras.txt")):
        if l.startswith("#") or not l.strip():
            continue
        p = l.split()
        assert p[1] == "OPENCV_FISHEYE", p[1]
        intr[int(p[0])] = (int(p[2]), int(p[3]), np.array(list(map(float, p[4:]))))
    T = np.asarray(pickle.load(open(os.path.join(d, "colmap_from_aria_transforms.pkl"), "rb"))["aria01"], float)
    regs = {}
    for l in open(os.path.join(d, "images_exo.txt")):
        p = l.split()
        if len(p) < 10:
            continue
        q = list(map(float, p[1:5])); t = np.array(list(map(float, p[5:8])))
        R = Rotation.from_quat([q[1], q[2], q[3], q[0]]).as_matrix()
        regs.setdefault(p[9].split("/")[0], []).append((R, t, int(p[8])))
    rig = {}
    for cam, rr in sorted(regs.items()):
        Rm = Rotation.from_matrix(np.stack([r[0] for r in rr])).mean().as_matrix()
        tm = np.median(np.stack([r[1] for r in rr]), 0)
        spread = max(np.degrees(Rotation.from_matrix(r[0].T @ Rm).magnitude()) for r in rr)
        W, H, pp = intr[rr[0][2]]
        A = np.eye(4); A[:3, :3] = Rm; A[:3, 3] = tm
        A = A @ T                               # aria01 world -> camera (colmap units)
        rig[cam] = dict(cam=OpenCVFisheyeCamera(pp[0], pp[1], pp[2], pp[3], pp[4:8], W, H),
                        A=A, reg_spread_deg=spread, n_regs=len(rr))
    return rig


def load_joints(sub):
    """Returns (frames, X) with X: (F, 34, 3) world joints (2 people x COCO-17), conf mask (F, 34)."""
    fs = sorted(glob.glob(os.path.join(ROOT, sub, "processed_data/poses3d/*.npy")))
    frames = np.array([int(os.path.basename(f)[:-4]) for f in fs])
    X, C = [], []
    for f in fs:
        p = np.load(f, allow_pickle=True).item()
        arr = [np.asarray(p.get(k, np.full((17, 4), np.nan)), float) for k in ("aria01", "aria02")]
        a = np.concatenate(arr)
        X.append(a[:, :3]); C.append(a[:, 3] > 0)
    return frames, np.stack(X), np.stack(C)


def to_camera(A, X):
    Xh = np.concatenate([X, np.ones(X.shape[:-1] + (1,))], -1)
    return (Xh @ A.T)[..., :3]


def relative_pose(Ai, Aj):
    """X_j = R X_i + t (camera i coords -> camera j coords, colmap units)."""
    M = Aj @ np.linalg.inv(Ai)
    return M[:3, :3], M[:3, 3]

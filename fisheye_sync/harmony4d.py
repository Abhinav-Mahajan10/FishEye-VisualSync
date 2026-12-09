"""Harmony4D exo GoPro rig: calibration, camera poses and 3D joints (2 people x COCO-17).

Conventions follow the authors' code (lib/datasets/exo_camera.py): world = aria01 coordinates,
X_colmap = T_colmap<-aria01 X (a similarity), X_cam = R_c X_colmap + t_c from COLMAP images.txt
(world-to-camera, quaternion qw qx qy qz), intrinsics OPENCV_FISHEYE (fx fy cx cy k1..k4). The exo
cameras are static; repeated COLMAP registrations agree to < 0.01 deg and we take their mean.
"""
import glob
import os
import pickle

import numpy as np
from scipy.spatial.transform import Rotation

from .cameras import OpenCVFisheyeCamera

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "raw", "h4d"))
JOINT_TYPES = (["head"] * 5 + ["shoulder"] * 2 + ["elbow"] * 2 + ["hand"] * 2 + ["hip"] * 2 + ["knee"] * 2
               + ["foot"] * 2) * 2
BINS = ["0-45", "45-90", "90-135", "135-180"]               # angle between the optical axes, degrees
# Sequences whose aria-to-colmap transform puts the projected joints on the people (checked by overlay).
# 05_sword2 and 15_mma4 do not; 03_grappling2 and 16_mma5 ship no transform.
VERIFIED = ("01_hugging", "06_sword3", "08_ballroom2")
# The camera pairs with downloaded video (one per bin and subsequence) and their frame count.
VIDEO_PAIRS = [("01_hugging/002_hugging", "cam03", "cam05"), ("01_hugging/002_hugging", "cam01", "cam08"),
               ("01_hugging/002_hugging", "cam03", "cam20"), ("01_hugging/002_hugging", "cam07", "cam17"),
               ("06_sword3/001_sword3", "cam15", "cam18"), ("06_sword3/001_sword3", "cam14", "cam18"),
               ("06_sword3/001_sword3", "cam14", "cam19"), ("06_sword3/001_sword3", "cam02", "cam12"),
               ("08_ballroom2/007_ballroom2", "cam10", "cam19"), ("08_ballroom2/007_ballroom2", "cam13", "cam17"),
               ("08_ballroom2/007_ballroom2", "cam02", "cam16"), ("08_ballroom2/007_ballroom2", "cam07", "cam17")]
VIDEO_FRAMES = 300


def subsequences():
    return sorted(os.path.relpath(d, ROOT) for v in VERIFIED for d in glob.glob(f"{ROOT}/{v}/*")
                  if glob.glob(f"{d}/processed_data/poses3d/*.npy"))


def load_rig(sub):
    """{camera name: (OpenCVFisheyeCamera, A)} with A the 4x4 map from aria01 world to camera coordinates."""
    d = f"{ROOT}/{sub}/colmap/workplace"
    intr = {}
    for line in open(f"{d}/cameras.txt"):
        p = line.split()
        if p and not line.startswith("#"):
            intr[int(p[0])] = (int(p[2]), int(p[3]), np.array(p[4:], float))
    regs = {}
    for line in open(f"{d}/images_exo.txt"):
        p = line.split()
        regs.setdefault(p[9].split("/")[0], []).append((Rotation.from_quat(np.array(p[1:5], float)[[1, 2, 3, 0]]),
                                                        np.array(p[5:8], float), int(p[8])))
    T = np.asarray(pickle.load(open(f"{d}/colmap_from_aria_transforms.pkl", "rb"))["aria01"], float)
    rig = {}
    for cam, r in sorted(regs.items()):
        A = np.eye(4)
        A[:3, :3] = Rotation.concatenate([x[0] for x in r]).mean().as_matrix()
        A[:3, 3] = np.median([x[1] for x in r], 0)
        W, H, p = intr[r[0][2]]
        rig[cam] = (OpenCVFisheyeCamera(*p[:4], p[4:8], W, H), A @ T)
    return rig


def load_joints(sub):
    """X: (F, 34, 3) world joints, C: (F, 34) confident, for the annotated frames in order."""
    X = np.array([np.concatenate([np.load(f, allow_pickle=True).item().get(p, np.full((17, 4), np.nan))
                                  for p in ("aria01", "aria02")])
                  for f in sorted(glob.glob(f"{ROOT}/{sub}/processed_data/poses3d/*.npy"))], float)
    return X[..., :3], X[..., 3] > 0


def view(rig, cam, X, C):
    """Projected joints and their visibility (confident and in front of the camera)."""
    camera, A = rig[cam]
    Xc = X @ A[:3, :3].T + A[:3, 3]
    return camera.project(Xc), C & (Xc[..., 2] > 0)


def relative_pose(rig, a, b):
    """X_b = R X_a + t."""
    M = rig[b][1] @ np.linalg.inv(rig[a][1])
    return M[:3, :3], M[:3, 3]


def axis_bin(R):
    """Bin of the angle between the optical axes of a pair with relative rotation R."""
    return BINS[min(int(np.degrees(np.arccos(np.clip(R[2, 2], -1, 1))) // 45), 3)]


def frame_paths(sub, cam, n=VIDEO_FRAMES):
    return [f"{ROOT}/{sub}/exo/{cam}/images/{f:05d}.jpg" for f in range(1, n + 1)]

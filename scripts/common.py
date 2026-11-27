import json
import os
import sys

import numpy as np

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO)

from fisheye_sync import data  # noqa: E402
from fisheye_sync.cameras import ScaramuzzaCamera  # noqa: E402
from fisheye_sync.geometry import kabsch  # noqa: E402

RESULTS = os.path.join(REPO, "results")
os.makedirs(RESULTS, exist_ok=True)


def cameras(dataset):
    pl, pr = data.calib_paths(dataset)
    return ScaramuzzaCamera(pl), ScaramuzzaCamera(pr)


def pose_path(dataset):
    return os.path.join(RESULTS, f"pose_{dataset}.json")


def session_key(dataset, name):
    """Calibration session: UnrealEgo2 has one rig; RW has one per capture date/subject
    (the left->right transform is exactly constant within a session and differs
    by 1-2 degrees between sessions, see results/gates.md)."""
    return "all" if dataset == "ue2" else "/".join(name.split("/")[1:3])


def load_pose(dataset, name, mode="session"):
    d = json.load(open(pose_path(dataset)))
    p = d["pooled"] if mode == "pooled" else d["sessions"][session_key(dataset, name)]
    return np.array(p["R"]), np.array(p["t"])


def fit_pose(dataset, seqs):
    """Fixed left->right rig transform from the provided camera-frame 3D joints."""
    Pl, Pr = [], []
    for name, path in seqs:
        s = data.load_sequence(dataset, name, path)
        m = np.isfinite(s["P_l"]).all(-1) & np.isfinite(s["P_r"]).all(-1)
        Pl.append(s["P_l"][m]); Pr.append(s["P_r"][m])
    Pl, Pr = np.concatenate(Pl), np.concatenate(Pr)
    R, t, resid = kabsch(Pl, Pr)
    return R, t, resid, len(Pl)


def rot_angle_deg(R):
    return float(np.degrees(np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))))


def selection_path(dataset):
    return os.path.join(RESULTS, f"selected_{dataset}.json")

"""UnrealEgo2 (ue2) and UnrealEgo-RW (rw) test sequences: 16 benchmark joints, calibration, rig pose."""
import glob
import json
import os

import numpy as np

from .cameras import ScaramuzzaCamera

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA, RESULTS = os.path.join(REPO, "data"), os.path.join(REPO, "results")
JOINTS = {"ue2": ["head", "neck_01", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "hand_l", "hand_r",
                  "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r"],
          "rw": ["Head", "Neck", "LeftArm", "RightArm", "LeftForeArm", "RightForeArm", "LeftHand", "RightHand",
                 "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg", "LeftFoot", "RightFoot", "LeftToeBase",
                 "RightToeBase"]}
CALIB = {"ue2": ["unrealego"] * 2, "rw": ["unrealego_rw_left", "unrealego_rw_right"]}       # left, right
JOINT_TYPES = ["head", "neck", "shoulder", "shoulder", "elbow", "elbow", "hand", "hand",
               "hip", "hip", "knee", "knee", "foot", "foot", "toe", "toe"]


def cameras(ds):
    return [ScaramuzzaCamera(f"{DATA}/calib/fisheye_calib_{c}_scaramuzza.json") for c in CALIB[ds]]


def test_sequences(ds):
    """Test sequences whose annotations are on disk."""
    split = {"ue2": "UnrealEgoData2", "rw": "UnrealEgoData_rw"}[ds]
    names = open(f"{DATA}/{split}/test.txt").read().split()
    return [n for n in names if os.path.isdir(f"{DATA}/raw/{ds}_test_pose/{n}/json")]


def load(ds, name):
    """uv_l, uv_r: (T, 16, 2) pixels; P_l, P_r: (T, 16, 3) camera-frame joints (cm). Cached in data/cache."""
    cache = f"{DATA}/cache/{ds}/{name.replace('/', '__')}.npz"
    if not os.path.exists(cache):
        files = sorted(glob.glob(f"{DATA}/raw/{ds}_test_pose/{name}/json/frame_*.json"),
                       key=lambda f: int(os.path.basename(f)[6:-5]))
        frames = [json.load(open(f))["joints"] for f in files]
        joints = list(frames[0])
        keys = {"uv_l": "camera_left_pts2d", "uv_r": "camera_right_pts2d",
                "P_l": "camera_left_pts3d", "P_r": "camera_right_pts3d"}
        arrays = {k: np.full((len(frames), len(joints), 3 if k[0] == "P" else 2), np.nan) for k in keys}
        for i, f in enumerate(frames):
            for j, joint in enumerate(joints):
                for k, v in keys.items():
                    if joint in f:
                        arrays[k][i, j] = f[joint][v]
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        np.savez_compressed(cache, joints=joints, **arrays)
    z = np.load(cache)
    idx = [list(z["joints"]).index(j) for j in JOINTS[ds]]
    return {k: z[k][:, idx] for k in ("uv_l", "uv_r", "P_l", "P_r")}


def selected(ds):
    return json.load(open(f"{RESULTS}/sequences.json"))[ds]


def session(ds, name):
    """UnrealEgo2 has one rig; each UnrealEgo-RW capture session (date/subject) has its own calibration."""
    return "all" if ds == "ue2" else "/".join(name.split("/")[1:3])


def rig_pose(ds, name):
    p = json.load(open(f"{RESULTS}/rig_poses.json"))[ds][session(ds, name)]
    return np.array(p["R"]), np.array(p["t"])


def frame_paths(name, side):
    """RGB frames of an UnrealEgo-RW sequence, one per annotated frame."""
    d = f"{DATA}/raw/rw_test_rgb/{name}/fisheye_final_image/camera_{side}"
    return [f"{d}/final_{i}.png" for i in range(len(glob.glob(f"{d}/final_*.png")))]

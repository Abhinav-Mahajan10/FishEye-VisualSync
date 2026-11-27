"""Loading UnrealEgo2 / UnrealEgo-RW annotation sequences into arrays (cached as .npz)."""
import glob
import json
import os
import numpy as np

ROOT = os.environ.get("FS_DATA", os.path.join(os.path.dirname(__file__), "..", "data"))
ROOT = os.path.abspath(ROOT)

# 16 benchmark joints (dataset names) and a shared type label for each.
JOINTS16 = {
    "ue2": ["head", "neck_01", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r",
            "hand_l", "hand_r", "thigh_l", "thigh_r", "calf_l", "calf_r",
            "foot_l", "foot_r", "ball_l", "ball_r"],
    "rw": ["Head", "Neck", "LeftArm", "RightArm", "LeftForeArm", "RightForeArm",
           "LeftHand", "RightHand", "LeftUpLeg", "RightUpLeg", "LeftLeg", "RightLeg",
           "LeftFoot", "RightFoot", "LeftToeBase", "RightToeBase"],
}
JOINT_TYPES16 = ["head", "neck", "shoulder", "shoulder", "elbow", "elbow", "hand", "hand",
                 "hip", "hip", "knee", "knee", "foot", "foot", "toe", "toe"]
LIMB_END_TYPES = ("hand", "foot", "toe")   # joints that carry the timing signal


def joint_type_ue2(name):
    """Coarse type for any of the 87 UnrealEgo2 joints (for the all-joints variant)."""
    n = name.lower()
    for key, typ in [("thumb", "finger"), ("index", "finger"), ("middle", "finger"),
                     ("ring", "finger"), ("pinky", "finger"), ("hand", "hand"),
                     ("lowerarm", "elbow"), ("upperarm", "shoulder"), ("clavicle", "shoulder"),
                     ("ball", "toe"), ("foot", "foot"), ("calf", "knee"), ("thigh", "hip"),
                     ("pelvis", "torso"), ("spine", "torso"), ("neck", "neck")]:
        if key in n:
            return typ
    return "head"   # head, jaw, eyes, eyelids, brows, mouth


def calib_paths(dataset):
    c = os.path.join(ROOT, "calib")
    if dataset == "ue2":
        p = os.path.join(c, "fisheye_calib_unrealego_scaramuzza.json")
        return p, p
    return (os.path.join(c, "fisheye_calib_unrealego_rw_left_scaramuzza.json"),
            os.path.join(c, "fisheye_calib_unrealego_rw_right_scaramuzza.json"))


def seq_dirs(dataset, split="test"):
    """Sequences of the split that exist on disk, as (relative name, abs path)."""
    split_file = {"ue2": "UnrealEgoData2", "rw": "UnrealEgoData_rw"}[dataset]
    names = [l.strip() for l in open(os.path.join(ROOT, split_file, f"{split}.txt")) if l.strip()]
    base = os.path.join(ROOT, "raw", {"ue2": "ue2_test_pose", "rw": "rw_test_pose"}[dataset])
    out = []
    for n in names:
        p = os.path.join(base, n)
        if os.path.isdir(os.path.join(p, "json")):
            out.append((n, p))
    return out


def _frame_files(path):
    fs = glob.glob(os.path.join(path, "json", "frame_*.json"))
    return sorted(fs, key=lambda f: int(os.path.basename(f)[6:-5]))


def load_sequence(dataset, name, path, cache=True):
    """Returns dict with
    joints: list of names; uv_l, uv_r: (T, J, 2); P_l, P_r: (T, J, 3) camera-frame 3D (cm);
    frame_ids: (T,) json frame index; for rw also ego_l, ego_r raw video frame indices;
    for ue2 also cam_l_trans/rot, cam_r_trans/rot (UE4 world, per frame).
    """
    cdir = os.path.join(ROOT, "cache", dataset)
    cfile = os.path.join(cdir, name.replace("/", "__") + ".npz")
    if cache and os.path.exists(cfile):
        z = np.load(cfile, allow_pickle=False)
        d = {k: z[k] for k in z.files}
        d["joints"] = [str(j) for j in d["joints"]]
        return d
    files = _frame_files(path)
    frames = [json.load(open(f)) for f in files]
    joints = list(frames[0]["joints"].keys())
    T, J = len(frames), len(joints)
    d = {k: np.full((T, J, n), np.nan) for k, n in
         [("uv_l", 2), ("uv_r", 2), ("P_l", 3), ("P_r", 3)]}
    for i, fr in enumerate(frames):
        for j, jn in enumerate(joints):
            jd = fr["joints"].get(jn)
            if jd is None:
                continue
            d["uv_l"][i, j] = jd["camera_left_pts2d"]
            d["uv_r"][i, j] = jd["camera_right_pts2d"]
            d["P_l"][i, j] = jd["camera_left_pts3d"]
            d["P_r"][i, j] = jd["camera_right_pts3d"]
    d["frame_ids"] = np.array([int(os.path.basename(f)[6:-5]) for f in files])
    if dataset == "rw":
        d["ego_l"] = np.array([fr["ego_frame_left"] for fr in frames])
        d["ego_r"] = np.array([fr["ego_frame_right"] for fr in frames])
    else:
        for side in ("left", "right"):
            d[f"cam_{side[0]}_trans"] = np.array([fr[f"camera_{side}"]["trans"] for fr in frames], float)
            d[f"cam_{side[0]}_rot"] = np.array([fr[f"camera_{side}"]["rot"] for fr in frames], float)
    d["joints"] = np.array(joints)
    if cache:
        os.makedirs(cdir, exist_ok=True)
        np.savez_compressed(cfile, **d)
    d["joints"] = joints
    return d


def select_joints(seq, dataset, joint_set="16"):
    """Returns (indices into seq['joints'], type labels)."""
    names = seq["joints"]
    if joint_set == "16":
        want = JOINTS16[dataset]
        idx = [names.index(n) for n in want]
        return np.array(idx), list(JOINT_TYPES16)
    assert dataset == "ue2", "all-joints variant only exists for UnrealEgo2"
    return np.arange(len(names)), [joint_type_ue2(n) for n in names]

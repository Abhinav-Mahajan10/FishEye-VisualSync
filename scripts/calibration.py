"""How offset recovery degrades with calibration error and pixel noise, and with VGGT poses.

Projected GT joints on the 12 UnrealEgo-RW sequences and the 12 Harmony4D video pairs (first 300 frames);
full clips and 10-frame snippets; RW also on the >= 60 deg subset. One error source at a time:
  rot    R' = Exp(alpha a) R, a random unit axis (5 per unit and level)
  trans  t rotated by alpha about a random axis perpendicular to it (5 per unit and level)
  noise  i.i.d. Gaussian pixel noise of std sigma in both views (3 seeds); level_deg = sigma / f
  vggt   the relative pose from VGGT on raw or rectified frames (vggt_poses.py) instead of the calibration
Output: results/sensitivity.csv, results/vggt_sync.csv
"""
import os
import sys
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy.spatial.transform import Rotation  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, search as S, unrealego as U  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402

LEVELS = {"rot": [0, 0.1, 0.25, 0.5, 1, 2, 4], "trans": [0, 0.1, 0.25, 0.5, 1, 2, 4],
          "noise rw": [0, 0.5, 1, 2, 4, 8], "noise h4d": [0, 1, 2, 4, 8, 16]}
SEEDS = {"rot": 5, "trans": 5, "noise": 3}


def load_units():
    units = {}
    for name in U.selected("rw"):
        s = U.load("rw", name)
        units[name] = ("rw", *U.cameras("rw"), *U.rig_pose("rw", name), s["uv_l"], s["uv_r"], True, True)
    for sub, a, b in H.VIDEO_PAIRS:
        rig = H.load_rig(sub)
        X, C = H.load_joints(sub)
        (uv_a, vis_a), (uv_b, vis_b) = (H.view(rig, c, X[:H.VIDEO_FRAMES], C[:H.VIDEO_FRAMES]) for c in (a, b))
        units[f"{sub} {a}-{b}"] = ("h4d", rig[a][0], rig[b][0], *H.relative_pose(rig, a, b), uv_a, uv_b, vis_a, vis_b)
    return units


def evaluate(info, cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r):
    ms = make_methods(cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r)
    subsets = ["all", ">=60"] if info["dataset"] == "rw" else ["all"]
    return S.evaluate(ms, cam_l.off_axis(uv_l), cam_r.off_axis(uv_r), info, ["full", 10], subsets)


def sweep(unit, kind, level):
    ds, cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r = UNITS[unit]
    f = (cam_l.K[0, 0] + cam_r.K[0, 0]) / 2
    rows = []
    for seed in range(1 if level == 0 else SEEDS[kind]):
        rng = S.rng(unit, kind, seed)
        R2, t2, ul, ur = R, t, uv_l, uv_r
        if kind == "rot":
            a = rng.normal(size=3)
            R2 = Rotation.from_rotvec(np.radians(level) * a / np.linalg.norm(a)).as_matrix() @ R
        elif kind == "trans":
            a = np.cross(t, rng.normal(size=3))
            t2 = Rotation.from_rotvec(np.radians(level) * a / np.linalg.norm(a)).apply(t)
        else:
            ul, ur = uv_l + level * rng.normal(size=uv_l.shape), uv_r + level * rng.normal(size=uv_r.shape)
        info = dict(dataset=ds, unit=unit, source="gt", sweep=kind, level=level,
                    level_deg=np.degrees(level / f) if kind == "noise" else level, seed=seed)
        rows += evaluate(info, cam_l, cam_r, R2, t2, ul, ur, vis_l, vis_r)
    return rows


def vggt(unit, pose):
    ds, cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r = UNITS[unit]
    if pose != "calib":
        R, t = POSES[unit, pose]
    return evaluate(dict(dataset=ds, unit=unit, source="gt", pose=pose), cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r)


UNITS = load_units()
v = pd.read_csv(f"{U.RESULTS}/vggt_poses.csv")
POSES = {(r.unit if r.dataset == "rw" else f"{r.unit} {r.cam_a}-{r.cam_b}", r.input):
         (np.array(r.R.split(), float).reshape(3, 3), np.array(r.t.split(), float)) for r in v.itertuples()}

if __name__ == "__main__":
    with Pool(16) as pool:
        sweeps = [pool.apply_async(sweep, (u, k, lv)) for k in SEEDS for u, x in UNITS.items()
                  for lv in LEVELS[k if k != "noise" else f"noise {x[0]}"]]
        poses = [pool.apply_async(vggt, (u, p)) for u in UNITS for p in ["calib", "raw", "rect90", "rect120"]]
        for out, name in [(sweeps, "sensitivity"), (poses, "vggt_sync")]:
            pd.DataFrame([r for o in out for r in o.get()]).drop(columns=["cost_true", "cost_wrong"]).to_csv(
                f"{U.RESULTS}/{name}.csv", index=False, float_format="%.6g")

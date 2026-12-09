"""Offset recovery with correspondences from video, next to the projected GT joints on the same units.

Harmony4D: the 12 camera pairs with video, first 300 frames. UnrealEgo-RW: the 12 sequences with video.
rtmw<k>: RTMW detections (detect.py) with score >= k. cotracker: CoTracker3 tracks (track.py), seeded at
the GT joints in the first frame of each clip, so the right camera has one set of tracks per injected offset.
Also the 2D distance of the kept detections and tracks from the projected GT joints, by joint type.
Output: results/real.csv, results/keypoint_errors.csv
"""
import os
import sys
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, search as S, unrealego as U  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402

CACHE = f"{U.DATA}/cache"
REGIMES = ["full", 10, 3]


def evaluate(info, cam_l, cam_r, R, t, sources, subsets, offsets=S.OFFSETS):
    rows = []
    for source, (uv_l, uv_r, vis_l, vis_r) in sources.items():
        ms = make_methods(cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r)
        rows += S.evaluate(ms, cam_l.off_axis(uv_l), cam_r.off_axis(uv_r), dict(info, source=source), REGIMES,
                           subsets, offsets)
    return rows


def distances(kp, kept, gt, types):
    e = np.linalg.norm(kp - gt, axis=-1)
    kept = kept & np.isfinite(e)
    return pd.DataFrame(dict(joint=np.broadcast_to(types, e.shape)[kept], error=e[kept]))


def h4d(sub, a, b):
    rig = H.load_rig(sub)
    X, C = H.load_joints(sub)
    X, C = X[:H.VIDEO_FRAMES], C[:H.VIDEO_FRAMES]
    R, t = H.relative_pose(rig, a, b)
    info = dict(dataset="h4d", unit=f"{sub} {a}-{b}", bin=H.axis_bin(R))
    gt = {c: H.view(rig, c, X, C) for c in (a, b)}
    det = {c: np.load(f"{CACHE}/det/det_h4d__{sub.replace('/', '__')}__{c}.npz") for c in (a, b)}
    trk = {c: np.load(f"{CACHE}/tracks/{sub.replace('/', '__')}__{c}.npz") for c in (a, b)}
    sources = {"gt": (gt[a][0], gt[b][0], gt[a][1], gt[b][1])}
    for k in (2, 3, 5):
        sources[f"rtmw{k}"] = (det[a]["kp"], det[b]["kp"], (det[a]["score"] >= k) & C, (det[b]["score"] >= k) & C)
    rows = evaluate(info, rig[a][0], rig[b][0], R, t, sources, ["all"])
    uv_a, vis_a = trk[a]["tracks"][:, 0], (trk[a]["vis"][:, 0] > 0.5) & C     # tracks seeded at the zero offset
    for k, d in enumerate(trk[b]["offsets"]):
        uv_b, vis_b = trk[b]["tracks"][:, k], (trk[b]["vis"][:, k] > 0.5) & C
        rows += evaluate(info, rig[a][0], rig[b][0], R, t, {"cotracker": (uv_a, uv_b, vis_a, vis_b)}, ["all"], [d])
    errs = {}
    for c in (a, b):
        kp, score, uv = det[c]["kp"], det[c]["score"], gt[c][0]
        errs["h4d", sub, c, "rtmw0"] = distances(kp, C, uv, H.JOINT_TYPES)
        errs["h4d", sub, c, "rtmw3"] = distances(kp, (score >= 3) & C, uv, H.JOINT_TYPES)
        errs["h4d", sub, c, "cotracker"] = distances(trk[c]["tracks"][:, 0], (trk[c]["vis"][:, 0] > 0.5) & C, uv,
                                                     H.JOINT_TYPES)
    return rows, errs


def rw(name):
    s = U.load("rw", name)
    det = {side: np.load(f"{CACHE}/det/det_rw__{name.replace('/', '__')}__{side}.npz") for side in ("left", "right")}
    kp_l, kp_r = det["left"]["kp"], det["right"]["kp"]
    sources = {"gt": (s["uv_l"], s["uv_r"], True, True)}
    for k in (2, 3, 5):
        sources[f"rtmw{k}"] = (kp_l, kp_r, det["left"]["score"] >= k, det["right"]["score"] >= k)
    rows = evaluate(dict(dataset="rw", unit=name, bin=""), *U.cameras("rw"), *U.rig_pose("rw", name), sources,
                    ["all", ">=45", ">=60"])
    errs = {}
    for side in ("left", "right"):
        kp, score, uv = det[side]["kp"], det[side]["score"], s[f"uv_{side[0]}"]
        errs["rw", name, side, "rtmw0"] = distances(kp, True, uv, U.JOINT_TYPES)
        errs["rw", name, side, "rtmw3"] = distances(kp, score >= 3, uv, U.JOINT_TYPES)
    return rows, errs


if __name__ == "__main__":
    with Pool(16) as pool:
        out = [pool.apply_async(h4d, p) for p in H.VIDEO_PAIRS] + [pool.apply_async(rw, (n,)) for n in U.selected("rw")]
        out = [o.get() for o in out]
    pd.DataFrame([r for rows, _ in out for r in rows]).drop(columns=["cost_true", "cost_wrong"]).to_csv(
        f"{U.RESULTS}/real.csv", index=False, float_format="%.6g")
    errs = {}
    for _, e in out:
        errs |= e                                       # Harmony4D cameras shared by two pairs count once
    e = pd.concat([df.assign(dataset=key[0], source=key[-1]) for key, df in errs.items()])
    g = e.groupby(["dataset", "source", "joint"], sort=False).error
    pd.DataFrame(dict(n=g.size(), median=g.median(), p90=g.quantile(0.9))).to_csv(
        f"{U.RESULTS}/keypoint_errors.csv", float_format="%.4g")

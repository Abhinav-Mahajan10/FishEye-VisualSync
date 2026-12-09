"""Per-frame 2D keypoints from RTMW (RTMPose whole-body via rtmlib + onnxruntime), no tracking.

Harmony4D: YOLOX person boxes, then RTMW per box. Detected people are assigned to the two GT identities by
the median distance to the projected GT skeletons (a match needs < 40 % of the skeleton's box diagonal),
the only use of GT. UnrealEgo-RW: one box covering the whole image (the wearer is the only person); the 16
joints map to nose, mean of the shoulders, shoulders, elbows, wrists, hips, knees, ankles and big toes.
Output: data/cache/det/det_<dataset>__<view>.npz with kp (T, J, 2) pixels and score (T, J).
"""
import itertools
import os
import sys

import cv2
import numpy as np
from rtmlib import Wholebody

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, unrealego as U  # noqa: E402

OUT = f"{U.DATA}/cache/det"
RW_JOINTS = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20]     # COCO-WholeBody, after head and neck
model = Wholebody(mode="performance", backend="onnxruntime", device="cuda")


def assign(kps, scores, gt):
    """Detected people (n, 133, 2) -> joints (34, 2) and scores (34,) in the GT person order."""
    kp, score = np.full((34, 2), np.nan), np.full(34, np.nan)
    cost = np.full((len(kps), 2), np.inf)
    for i, p in itertools.product(range(len(kps)), range(2)):
        g = gt[17 * p:17 * p + 17]
        ok = np.isfinite(g).all(1)
        if ok.sum() >= 5:
            dist = np.median(np.linalg.norm(kps[i, :17][ok] - g[ok], axis=1))
            if dist < 0.4 * np.linalg.norm(g[ok].max(0) - g[ok].min(0)):
                cost[i, p] = dist
    best = None                                 # most matched people, then the smallest total distance
    for people in itertools.permutations(range(len(kps)), min(2, len(kps))):
        for ids in itertools.permutations(range(2), len(people)):
            match = list(zip(people, ids))
            key = (sum(np.isfinite(cost[i, p]) for i, p in match), -sum(cost[i, p] for i, p in match))
            if key[0] and (best is None or key > best[0]):
                best = key, match
    for i, p in best[1] if best else []:
        if np.isfinite(cost[i, p]):
            kp[17 * p:17 * p + 17], score[17 * p:17 * p + 17] = kps[i, :17], scores[i, :17]
    return kp, score


views = {}
for sub, a, b in H.VIDEO_PAIRS:
    rig = H.load_rig(sub)
    X, C = H.load_joints(sub)
    for c in (a, b):
        views[f"h4d__{sub.replace('/', '__')}__{c}"] = H.frame_paths(sub, c), H.view(rig, c, X, C)[0]
for name in U.selected("rw"):
    for side in ("left", "right"):
        views[f"rw__{name.replace('/', '__')}__{side}"] = U.frame_paths(name, side), None

for key, (paths, gt) in views.items():
    if os.path.exists(f"{OUT}/det_{key}.npz") or (len(sys.argv) > 1 and key not in sys.argv[1:]):
        continue
    kp, score = [], []
    for f, path in enumerate(paths):
        im = cv2.imread(path)
        if gt is not None:
            boxes = model.det_model(im)
            k, s = model.pose_model(im, bboxes=boxes) if len(boxes) else (np.zeros((0, 133, 2)), np.zeros((0, 133)))
            k, s = assign(k, s, gt[f])
        else:
            k, s = model.pose_model(im, bboxes=np.array([[0, 0, im.shape[1], im.shape[0]]]))
            k = np.concatenate([k[0, [0]], k[0, [5, 6]].mean(0, keepdims=True), k[0, RW_JOINTS]])
            s = np.concatenate([s[0, [0]], s[0, [5, 6]].min(keepdims=True), s[0, RW_JOINTS]])
        kp.append(k)
        score.append(s)
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(f"{OUT}/det_{key}.npz", kp=np.array(kp, float), score=np.array(score, float))
    print(key, len(paths), "frames", flush=True)

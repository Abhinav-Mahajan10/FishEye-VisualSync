"""Per-frame 2D keypoints from RTMW (RTMPose whole-body, rtmlib + onnxruntime), no tracking.

Run in the `rtm` env with scripts/rtm_env.sh sourced (puts its cuDNN 9 on LD_LIBRARY_PATH) and
TORCH_HOME=data/models/torch (weights live there, not in /home).
- Harmony4D: YOLOX person boxes, then RTMW per box. Detected people are labelled person 0 / 1
  by matching to the projected GT skeletons (Hungarian on median joint distance; a match
  needs median distance < 40 % of the GT skeleton's box diagonal). This uses GT only for
  identity, the optimistic counterpart of seeding CoTracker3 at GT joints. Output joints:
  2 x COCO-17 in the GT order.
- UnrealEgo-RW: one box = the whole image (the wearer is the only person). The 16 RW joints map
  to head = nose, neck = mean of shoulders, then shoulders, elbows, wrists, hips, knees,
  ankles, big toes.
Output: data/cache/det/det_<key>.npz with kp (T, J, 2) full-res px, score (T, J), NaN if missing.
"""
import glob
import itertools
import os
import sys
import time

import cv2
import numpy as np
from rtmlib import Wholebody

D = os.path.join(os.path.dirname(__file__), "..", "data", "cache", "det")
wb = Wholebody(mode="performance", backend="onnxruntime", device="cuda")
RW_MAP = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20]


def assign(kps, scs, gt):
    """kps (n, 133, 2); gt (34, 2) -> (34, 2) kp, (34,) score, in GT person order."""
    out_k, out_s = np.full((34, 2), np.nan), np.full(34, np.nan)
    if len(kps) == 0:
        return out_k, out_s
    cost = np.full((len(kps), 2), np.inf)
    for i, p in itertools.product(range(len(kps)), range(2)):
        g = gt[17 * p:17 * (p + 1)]
        ok = np.all(np.isfinite(g), 1)
        if ok.sum() < 5:
            continue
        diag = np.linalg.norm(g[ok].max(0) - g[ok].min(0))
        dist = np.median(np.linalg.norm(kps[i, :17][ok] - g[ok], axis=1))
        if dist < 0.4 * diag:
            cost[i, p] = dist
    best, val = None, np.inf          # brute force over at most a handful of people
    for perm in itertools.permutations(range(len(kps)), min(2, len(kps))):
        for ps in itertools.permutations(range(2), len(perm)):
            v = sum(cost[i, p] for i, p in zip(perm, ps))
            n = sum(np.isfinite(cost[i, p]) for i, p in zip(perm, ps))
            if n and (best is None or (n, -v) > (best[0], -val)):
                best, val = (n, list(zip(perm, ps))), v
    if best:
        for i, p in best[1]:
            if np.isfinite(cost[i, p]):
                out_k[17 * p:17 * (p + 1)], out_s[17 * p:17 * (p + 1)] = kps[i, :17], scs[i, :17]
    return out_k, out_s


for fn in sorted(glob.glob(f"{D}/gt_*.npz")):
    key = os.path.basename(fn)[3:-4]
    out = f"{D}/det_{key}.npz"
    if os.path.exists(out):
        continue
    z = np.load(fn)
    uv, paths = z["uv"], z["paths"]
    K, S = [], []
    t0 = time.time()
    for f, p in enumerate(paths):
        im = cv2.imread(str(p))
        if key.startswith("h4d"):
            boxes = wb.det_model(im)
            if len(boxes):
                k, s = wb.pose_model(im, bboxes=boxes)
            else:
                k, s = np.zeros((0, 133, 2)), np.zeros((0, 133))
            k, s = assign(k, s, uv[f])
        else:
            H, W = im.shape[:2]
            k, s = wb.pose_model(im, bboxes=np.array([[0, 0, W, H]]))
            k, s = k[0], s[0]
            k = np.concatenate([k[[0]], k[[5, 6]].mean(0, keepdims=True), k[RW_MAP]])
            s = np.concatenate([s[[0]], s[[5, 6]].min(keepdims=True), s[RW_MAP]])
        K.append(k); S.append(s)
    np.savez_compressed(out, kp=np.array(K, float), score=np.array(S, float))
    print(key, len(paths), "frames %.0fs" % (time.time() - t0), flush=True)

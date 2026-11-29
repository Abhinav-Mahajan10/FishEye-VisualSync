"""Round 6, step 1: RTMW on head-mounted fisheye video, keeping ALL 133 whole-body keypoints and
a per-keypoint uncertainty from the detector's own output distribution.

Same detector and crop as round 4/5 (RTMW-x 384x288 "performance", whole image as the person box,
raw fisheye image). What is new is what we keep:
  kp      (T, 133, 2)  argmax location in full-res px (identical to rtmlib's output)
  score   (T, 133)     min(max_x, max_y) of the SimCC logits
  score_mean (T, 133)  mean(max_x, max_y) = rtmlib's own score, the one round 4/5 thresholded at 3
                       (its per-joint kept counts match round 5 to within 0.3 %)
  sig     (T, 133, 2)  std of the SimCC distribution along x and y, in full-res px.
                       RTMW is trained with KL loss against softmax(beta * logits), beta = 10, so
                       p = softmax(10 * simcc) is the model's own 1D distribution per axis.
  kp_soft (T, 133, 2)  mean of that distribution (for reference)
Output: data/cache/det133/<seq key>__<side>.npz
Run: CUDA_VISIBLE_DEVICES=<gpu> python 25_det_full.py
"""
import glob
import os
import sys
import time

import cv2
import onnxruntime
onnxruntime.preload_dlls()   # CUDA / cuDNN from the pip nvidia-* wheels
import numpy as np
from rtmlib import Wholebody

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
RGB = os.path.join(REPO, "data", "raw", "rw_test_rgb")
OUT = os.path.join(REPO, "data", "cache", "det133")
os.makedirs(OUT, exist_ok=True)
BETA, SPLIT = 10.0, 2.0

wb = Wholebody(mode="performance", backend="onnxruntime", device="cuda")
pm = wb.pose_model


def softmax(z):
    z = z - z.max(-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(-1, keepdims=True)


def detect(im):
    H, W = im.shape[:2]
    img, center, scale = pm.preprocess(im, [0, 0, W, H])
    sx, sy = pm.inference(img)                     # (1, K, Wx), (1, K, Wy)
    sx, sy = sx[0], sy[0]
    to_img = scale / np.asarray(pm.model_input_size) / SPLIT   # bins -> full-res px, per axis
    off = center - scale / 2
    ax, ay = np.argmax(sx, 1), np.argmax(sy, 1)
    mx, my = sx.max(1), sy.max(1)
    kp = np.stack([ax, ay], -1) * to_img + off
    px, py = softmax(BETA * sx), softmax(BETA * sy)
    bx, by = np.arange(sx.shape[1]), np.arange(sy.shape[1])
    mux, muy = px @ bx, py @ by
    sdx = np.sqrt(np.maximum(px @ bx ** 2 - mux ** 2, 0))
    sdy = np.sqrt(np.maximum(py @ by ** 2 - muy ** 2, 0))
    return dict(kp=kp, score=np.minimum(mx, my), score_mean=(mx + my) / 2,
                sig=np.stack([sdx, sdy], -1) * to_img,
                kp_soft=np.stack([mux, muy], -1) * to_img + off)


seqs = sorted(os.path.relpath(d, RGB) for d in glob.glob(os.path.join(RGB, "studio", "*", "*", "seq_*")))
only = sys.argv[1:]
for seq in seqs:
    if only and seq not in only:
        continue
    for side in ("left", "right"):
        out = os.path.join(OUT, f"{seq.replace('/', '__')}__{side}.npz")
        if os.path.exists(out):
            continue
        n_json = len(glob.glob(os.path.join(REPO, "data", "raw", "rw_test_pose", seq, "json", "frame_*.json")))
        paths = [os.path.join(RGB, seq, "fisheye_final_image", f"camera_{side}", f"final_{i}.png") for i in range(n_json)]
        if not all(os.path.exists(p) for p in paths):
            print("incomplete, skipped:", seq, side, flush=True)
            continue
        t0 = time.time()
        res = [detect(cv2.imread(p)) for p in paths]
        np.savez_compressed(out, **{k: np.array([r[k] for r in res], np.float32) for k in res[0]})
        print(seq, side, len(paths), "frames %.0fs" % (time.time() - t0), flush=True)

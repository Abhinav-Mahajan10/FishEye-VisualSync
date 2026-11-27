"""CoTracker3 tracks on Harmony4D GoPro video, seeded at the projected GT joints.

For every camera used in results/h4d_track_pairs.csv: frames 1..T are loaded at 1/4
resolution (960 x 540; CoTracker resizes to 384 x 512 internally anyway). Seeds: the 34
projected joints (2 people x COCO-17) at frame index 12 + d for every injected offset d,
so each clip is tracked from its own first frame (as in 08_cotracker.py). Tracks are
stored in full-resolution pixels. Output: results/stretch/h4d_tracks/<sub>__<cam>.npz
"""
import csv
import os
import sys
import time

import cv2
import numpy as np
import torch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS  # noqa: E402
from fisheye_sync import harmony4d as H  # noqa: E402

sys.path.insert(0, "/data/user_storage/riu/third_party/co-tracker")
from cotracker.predictor import CoTrackerPredictor  # noqa: E402

CKPT = "/data/user_storage/riu/baselines_data/trackersplat/_workdir/checkpoints/scaled_offline.pth"
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
M, T, S = 12, 300, 4
OUT = f"{RESULTS}/stretch/h4d_tracks"
os.makedirs(OUT, exist_ok=True)
torch.set_num_threads(2)
model = CoTrackerPredictor(checkpoint=CKPT, offline=True, window_len=60).cuda().eval()

rows = list(csv.DictReader(open(f"{RESULTS}/h4d_track_pairs.csv")))
todo = sorted({(r["sub"], c) for r in rows for c in (r["cam_a"], r["cam_b"])})
for sub, cam in todo:
    fn = f"{OUT}/{sub.replace('/', '__')}__{cam}.npz"
    if os.path.exists(fn):
        continue
    if len([f for f in os.listdir(os.path.join(H.ROOT, sub, "exo", cam, "images"))
            if not f.endswith(".part")]) < T if os.path.isdir(os.path.join(H.ROOT, sub, "exo", cam, "images")) else True:
        print("frames incomplete, skipping for now:", sub, cam, flush=True)
        continue
    rig = H.load_rig(sub)
    frames, X, C = H.load_joints(sub)
    frames, X = frames[:T], X[:T]
    uv = rig[cam]["cam"].project(H.to_camera(rig[cam]["A"], X))          # (T, 34, 2) full res
    imgs = []
    for f in frames:
        im = cv2.imread(os.path.join(H.ROOT, sub, "exo", cam, "images", f"{f:05d}.jpg"))
        imgs.append(cv2.resize(im, (im.shape[1] // S, im.shape[0] // S), interpolation=cv2.INTER_AREA)[:, :, ::-1])
    video = torch.from_numpy(np.stack(imgs)).permute(0, 3, 1, 2)[None].float().cuda()
    starts = [M + d for d in OFFSETS]
    q = []
    for f0 in starts:
        seed = np.nan_to_num(uv[f0], nan=-100.0) / S
        q.append(np.concatenate([np.full((len(seed), 1), f0), seed], 1))
    q = torch.from_numpy(np.concatenate(q)).float()[None].cuda()
    t0 = time.time()
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        tracks, vis = model(video, queries=q)
    tracks = tracks[0].float().cpu().numpy().reshape(T, len(starts), uv.shape[1], 2) * S
    vis = vis[0].float().cpu().numpy().reshape(T, len(starts), uv.shape[1])
    np.savez_compressed(fn, tracks=tracks, vis=vis, offsets=np.array(OFFSETS), max_inject=M, frames=frames)
    print(f"{sub} {cam}: {time.time() - t0:.1f}s peak {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
    del video
    torch.cuda.empty_cache()

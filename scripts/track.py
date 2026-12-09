"""CoTracker3 tracks on the Harmony4D cameras with video, seeded at the projected GT joints.

Each camera's 300 frames are tracked at 1/4 resolution (960 x 540) with 34 queries at frame M + d for every
injected offset d, so that each clip is tracked from its own first frame and the seeds do not leak the
offset. Needs github.com/facebookresearch/co-tracker installed and its scaled_offline.pth checkpoint in
data/models/. Output: data/cache/tracks/<sub>__<cam>.npz with tracks (T, offsets, 34, 2) in full-resolution
pixels and vis (T, offsets, 34).
"""
import os
import sys

import cv2
import numpy as np
import torch
from cotracker.predictor import CoTrackerPredictor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, search as S, unrealego as U  # noqa: E402

OUT = f"{U.DATA}/cache/tracks"
SCALE = 4
model = CoTrackerPredictor(checkpoint=f"{U.DATA}/models/scaled_offline.pth", offline=True, window_len=60).cuda().eval()
os.makedirs(OUT, exist_ok=True)
for sub, cam in dict.fromkeys((sub, c) for sub, a, b in H.VIDEO_PAIRS for c in (a, b)):
    fn = f"{OUT}/{sub.replace('/', '__')}__{cam}.npz"
    if os.path.exists(fn) or (len(sys.argv) > 1 and cam not in sys.argv[1:]):
        continue
    rig = H.load_rig(sub)
    X, C = H.load_joints(sub)
    uv = H.view(rig, cam, X[:H.VIDEO_FRAMES], C[:H.VIDEO_FRAMES])[0]
    frames = [cv2.imread(p) for p in H.frame_paths(sub, cam)]
    frames = [cv2.resize(f, (f.shape[1] // SCALE, f.shape[0] // SCALE), interpolation=cv2.INTER_AREA)[:, :, ::-1]
              for f in frames]
    video = torch.from_numpy(np.stack(frames)).permute(0, 3, 1, 2)[None].float().cuda()
    queries = np.concatenate([np.c_[np.full(len(uv[0]), S.M + d), np.nan_to_num(uv[S.M + d], nan=-100) / SCALE]
                              for d in S.OFFSETS])
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        tracks, vis = model(video, queries=torch.from_numpy(queries).float()[None].cuda())
    shape = (len(frames), len(S.OFFSETS), uv.shape[1])
    np.savez_compressed(fn, tracks=tracks[0].float().cpu().numpy().reshape(*shape, 2) * SCALE,
                        vis=vis[0].float().cpu().numpy().reshape(shape), offsets=S.OFFSETS)
    print(sub, cam, flush=True)

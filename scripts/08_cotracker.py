"""Stretch goal: CoTracker3 (offline) tracks on raw RW fisheye video, seeded at GT joints.

Seeding protocol (no sync leak): each view is seeded at the first frame of ITS OWN clip.
The left clip always starts at frame MAX_INJECT, so the left view is seeded once at that
frame. The right clip for injected offset d starts at MAX_INJECT + d, so the right view
gets one set of 16 seeds per d, at frame MAX_INJECT + d. Joint identity gives the
cross-view match. One CoTracker call per view handles all seed sets (queries carry
their own start frame). Output: results/stretch/tracks_<seq>.npz
"""
import argparse
import glob
import os
import sys
import time

import cv2
import numpy as np
import torch

from common import RESULTS, data

COTRACKER_REPO = "/data/user_storage/riu/third_party/co-tracker"
CKPT = "/data/user_storage/riu/baselines_data/trackersplat/_workdir/checkpoints/scaled_offline.pth"
sys.path.insert(0, COTRACKER_REPO)
from cotracker.predictor import CoTrackerPredictor  # noqa: E402

OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
MAX_INJECT = 12
RGB_ROOT = os.path.join(data.ROOT, "raw", "rw_test_rgb")

ap = argparse.ArgumentParser()
ap.add_argument("seqs", nargs="+")
args = ap.parse_args()
os.makedirs(f"{RESULTS}/stretch", exist_ok=True)
torch.set_num_threads(2)

model = CoTrackerPredictor(checkpoint=CKPT, offline=True, window_len=60).cuda().eval()


def load_video(seq, side):
    d = os.path.join(RGB_ROOT, seq, "fisheye_final_image", f"camera_{side}")
    n = len(glob.glob(os.path.join(d, "final_*.png")))
    frames = [cv2.imread(os.path.join(d, f"final_{i}.png"))[:, :, ::-1] for i in range(n)]
    return torch.from_numpy(np.stack(frames)).permute(0, 3, 1, 2)[None].float()   # 1,T,3,H,W


for seq in args.seqs:
    name, path = [x for x in data.seq_dirs("rw") if x[0] == seq][0]
    s = data.load_sequence("rw", name, path)
    idx, _ = data.select_joints(s, "rw", "16")
    out = {}
    for side in ["left", "right"]:
        video = load_video(seq, side)
        assert video.shape[1] == len(s["frame_ids"]), (video.shape, len(s["frame_ids"]))
        uv = s[f"uv_{side[0]}"][:, idx]
        starts = [MAX_INJECT] if side == "left" else [MAX_INJECT + d for d in OFFSETS]
        q = np.concatenate([np.concatenate([np.full((len(idx), 1), f), uv[f]], 1) for f in starts])
        queries = torch.from_numpy(q).float()[None].cuda()
        t0 = time.time()
        with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
            tracks, vis = model(video.cuda(), queries=queries)
        tracks = tracks[0].float().cpu().numpy().reshape(video.shape[1], len(starts), len(idx), 2)
        vis = vis[0].float().cpu().numpy().reshape(video.shape[1], len(starts), len(idx))
        out[f"tracks_{side}"], out[f"vis_{side}"] = tracks, vis
        print(f"{seq} {side}: T={video.shape[1]} queries={q.shape[0]} {time.time() - t0:.1f}s "
              f"peak mem {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
        del video
        torch.cuda.empty_cache()
    np.savez_compressed(f"{RESULTS}/stretch/tracks_{seq.replace('/', '__')}.npz",
                        offsets=np.array(OFFSETS), max_inject=MAX_INJECT, **out)

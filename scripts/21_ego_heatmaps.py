"""2D joints for head-mounted fisheye video from the UnrealEgo authors' egocentric heatmap network.

Network: HeatMap_UnrealEgo_Shared from Akada et al., CVPR 2024 (third_party/akada_ue2,
github.com/hiroyasuakada/3D-Human-Pose-Perception-from-Egocentric-Stereo-Videos), weights from
the authors' Google Drive (data/models/akada/<variant>/best_net_HeatMap.pth):
  rw_ft   = pre-trained on UnrealEgo2, fine-tuned on UnrealEgo-RW (train split)
  rw_only = trained on UnrealEgo-RW only
  ue2     = trained on UnrealEgo2 only
Our sequences are from the test splits.

The network is STEREO: the decoder concatenates left and right features, so each view's
heatmaps depend on the frame given for the other view. Feeding the true synchronised pair would
leak the answer, so each view gets a partner frame unrelated to the true pairing:
  shuffle = partner is the other camera at a random permuted frame (fixed seed)
  self    = the view itself in both slots
  sync    = the true synchronised pair (LEAKS sync; reference for 2D accuracy only, never used
            in the offset search)
Joints: 15 heatmaps = the 16 RW joints minus the head (order JOINTS16[1:]; checked against GT).
Head is set to NaN. Sub-cell peaks by a 5 x 5 soft-argmax around the maximum; confidence =
peak value. Output: data/cache/ego/<variant>_<pairing>__<seq>.npz with kp (2, T, 16, 2) for
(left, right), conf (2, T, 16).
"""
import argparse
import os
import sys
import time

import numpy as np
import torch

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO)
from fisheye_sync.ego_net import load_net, peaks, prep, DEV  # noqa: E402,F401

ap = argparse.ArgumentParser()
ap.add_argument("--variants", nargs="+", default=["rw_ft"])
ap.add_argument("--pairings", nargs="+", default=["shuffle", "self", "sync"])
ap.add_argument("--seqs", nargs="+", default=None, help="keys as in data/cache/det/gt_rw__*")
args = ap.parse_args()
torch.set_num_threads(2)
D = os.path.join(REPO, "data", "cache", "det")
OUT = os.path.join(REPO, "data", "cache", "ego")
os.makedirs(OUT, exist_ok=True)
keys = args.seqs or sorted({os.path.basename(f)[3:-4].rsplit("__", 1)[0]
                            for f in os.listdir(D) if f.startswith("gt_rw__")})
for variant in args.variants:
    net = load_net(variant)
    for key in keys:
        paths = {s: np.load(f"{D}/gt_{key}__{s}.npz")["paths"] for s in ("left", "right")}
        T = len(paths["left"])
        imgs = {s: [prep(str(p)) for p in paths[s]] for s in paths}
        W = imgs["left"][0][1]
        perm = np.random.default_rng(1).permutation(T)
        for pairing in args.pairings:
            fn = f"{OUT}/{variant}_{pairing}__{key}.npz"
            if os.path.exists(fn):
                continue
            t0 = time.time()
            kp, conf = np.full((2, T, 16, 2), np.nan), np.full((2, T, 16), np.nan)
            for v, side in enumerate(("left", "right")):
                other = "right" if side == "left" else "left"
                for i0 in range(0, T, 16):
                    ii = range(i0, min(T, i0 + 16))
                    me = torch.stack([imgs[side][i][0] for i in ii])
                    partner = torch.stack([{"shuffle": imgs[other][perm[i]][0], "self": imgs[side][i][0],
                                            "sync": imgs[other][i][0]}[pairing] for i in ii])
                    L, R = (me, partner) if side == "left" else (partner, me)
                    with torch.no_grad():
                        hm = net(L.to(DEV), R.to(DEV)).float().cpu().numpy()   # (B, 30, 64, 64): left 15, right 15
                    for b, i in enumerate(ii):
                        k, c = peaks(hm[b, :15] if side == "left" else hm[b, 15:], W)
                        kp[v, i, 1:], conf[v, i, 1:] = k, c
            np.savez_compressed(fn, kp=kp, conf=conf)
            print(variant, pairing, key, f"{time.time() - t0:.0f}s", flush=True)

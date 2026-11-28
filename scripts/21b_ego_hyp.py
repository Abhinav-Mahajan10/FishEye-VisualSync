"""Hypothesis-conditioned egocentric joints: run the stereo heatmap network once per candidate
frame shift instead of once per frame.

For a candidate offset c and injected offset d, the search pairs left original frame g with
right original frame g + delta, delta = d - c (see 22_ego_eval.py / search.make_clips). For every
delta in [-27, 27] we run the network on the pairs (L_g, R_{g+delta}) and keep both views'
joints. The joints used to score a hypothesis therefore come from exactly the frame pairing that
hypothesis proposes. Nothing uses the true synchronisation: at the true hypothesis the network
happens to see a synchronised pair, which is the signal we want to exploit.
Output: data/cache/ego_hyp/<variant>__<key>.npz with
  kp (55, 2, T, 16, 2): [delta index, view (left joint of frame g / right joint of frame g+delta),
                         g, joint, xy]; conf (55, 2, T, 16); deltas (55,)
"""
import argparse
import os
import sys
import time

import numpy as np
import torch

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, REPO)
from fisheye_sync import ego_net as eh  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--variant", default="rw_ft")
ap.add_argument("--seqs", nargs="+", default=None)
args = ap.parse_args()
D = os.path.join(REPO, "data", "cache", "det")
OUT = os.path.join(REPO, "data", "cache", "ego_hyp")
os.makedirs(OUT, exist_ok=True)
DELTAS = np.arange(-27, 28)
net = eh.load_net(args.variant)
keys = args.seqs or sorted({os.path.basename(f)[3:-4].rsplit("__", 1)[0]
                            for f in os.listdir(D) if f.startswith("gt_rw__")})
for key in keys:
    fn = f"{OUT}/{args.variant}__{key}.npz"
    if os.path.exists(fn):
        continue
    t0 = time.time()
    paths = {s: np.load(f"{D}/gt_{key}__{s}.npz")["paths"] for s in ("left", "right")}
    T = len(paths["left"])
    imgs = {s: torch.stack([eh.prep(str(p))[0] for p in paths[s]]) for s in paths}
    W = eh.prep(str(paths["left"][0]))[1]
    kp = np.full((len(DELTAS), 2, T, 16, 2), np.nan, np.float32)
    conf = np.full((len(DELTAS), 2, T, 16), np.nan, np.float32)
    for di, dl in enumerate(DELTAS):
        g = np.arange(max(0, -dl), min(T, T - dl))
        for b0 in range(0, len(g), 32):
            gg = g[b0:b0 + 32]
            with torch.no_grad():
                hm = net(imgs["left"][gg].to(eh.DEV), imgs["right"][gg + dl].to(eh.DEV)).float().cpu().numpy()
            for b, gi in enumerate(gg):
                for v, sl in enumerate((slice(0, 15), slice(15, 30))):
                    k, c = eh.peaks(hm[b, sl], W)
                    kp[di, v, gi, 1:], conf[di, v, gi, 1:] = k, c
    np.savez_compressed(fn, kp=kp, conf=conf, deltas=DELTAS)
    print(args.variant, key, T, f"frames {time.time() - t0:.0f}s", flush=True)

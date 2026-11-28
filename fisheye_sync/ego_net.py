"""Helpers for the UnrealEgo authors' egocentric stereo heatmap network (Akada et al., CVPR 2024),
cloned into third_party/akada_ue2 (see EGO_RW.md). Used by scripts/21_ego_heatmaps.py and 21b_ego_hyp.py."""
import os
import sys
from types import SimpleNamespace

import numpy as np
import torch
from PIL import Image

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(REPO, "third_party", "akada_ue2"))
from model.network import HeatMap_UnrealEgo_Shared  # noqa: E402

DEV = "cuda" if torch.cuda.is_available() else "cpu"
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])


def load_net(variant):
    net = HeatMap_UnrealEgo_Shared(SimpleNamespace(init_ImageNet=False, num_heatmap=15))
    sd = torch.load(os.path.join(REPO, "data", "models", "akada", variant, "best_net_HeatMap.pth"),
                    map_location="cpu", weights_only=True)
    net.load_state_dict({k.replace("_orig_mod.", ""): v for k, v in sd.items()})
    return net.eval().to(DEV)


def prep(path):
    im = Image.open(path).convert("RGB")
    W = im.size[0]
    x = (np.asarray(im.resize((256, 256), Image.BICUBIC), np.float32) / 255 - MEAN) / STD
    return torch.from_numpy(x.transpose(2, 0, 1).astype(np.float32)), W


def peaks(hm, W):
    """hm (15, 64, 64) -> kp (15, 2) in original pixels, conf (15,)."""
    J, h, w = hm.shape
    kp, conf = np.zeros((J, 2)), np.zeros(J)
    for j in range(J):
        y, x = np.unravel_index(np.argmax(hm[j]), (h, w))
        y0, y1, x0, x1 = max(0, y - 2), min(h, y + 3), max(0, x - 2), min(w, x + 3)
        win = np.clip(hm[j, y0:y1, x0:x1], 0, None)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        s = win.sum()
        cy, cx = ((yy * win).sum() / s, (xx * win).sum() / s) if s > 0 else (y, x)
        kp[j] = ((cx + 0.5) * W / w - 0.5, (cy + 0.5) * W / h - 0.5)
        conf[j] = hm[j, y, x]
    return kp, conf



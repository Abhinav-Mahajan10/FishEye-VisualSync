"""Why the UnrealEgo authors' stereo joint network (Akada et al., CVPR 2024) cannot drive the search.

The network sees both views at once. For every frame shift delta the search can propose (|d - c| <= 27) it
is run on the pairs (left frame g, right frame g + delta), keeping both views' joints (data/cache/ego_hyp).
Per shift we compare the median ray error of these joints (heatmap peak >= 0.4 in both views) with that of
the GT joints at the same pairing, next to the network's mean heatmap peak.
Needs github.com/hiroyasuakada/3D-Human-Pose-Perception-from-Egocentric-Stereo-Videos cloned into
third_party/akada_ue2 and the authors' rw_ft weights in data/models/akada/. Output: results/egonet.csv
"""
import os
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import torch
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import unrealego as U  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402

sys.path.insert(0, f"{U.REPO}/third_party/akada_ue2")
from model.network import HeatMap_UnrealEgo_Shared  # noqa: E402

DELTAS = np.arange(-27, 28)
SHIFTS = [0, 1, 3, 8, 20]
CACHE = f"{U.DATA}/cache/ego_hyp"
MEAN, STD = np.array([0.485, 0.456, 0.406]), np.array([0.229, 0.224, 0.225])


def image(path):
    im = Image.open(path).convert("RGB").resize((256, 256), Image.BICUBIC)
    return torch.from_numpy(((np.asarray(im, np.float32) / 255 - MEAN) / STD).transpose(2, 0, 1).astype(np.float32))


def peaks(hm, width):
    """Heatmaps (15, 64, 64) -> joints (15, 2) in image pixels by a 5 x 5 soft-argmax at the maximum, peak values."""
    kp, conf = np.zeros((len(hm), 2)), np.zeros(len(hm))
    for j, h in enumerate(hm):
        y, x = np.unravel_index(np.argmax(h), h.shape)
        y0, x0 = max(0, y - 2), max(0, x - 2)
        w = np.clip(h[y0:y + 3, x0:x + 3], 0, None)
        yy, xx = np.mgrid[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]
        cy, cx = ((yy * w).sum() / w.sum(), (xx * w).sum() / w.sum()) if w.sum() > 0 else (y, x)
        kp[j] = ((cx + 0.5) * width / h.shape[1] - 0.5, (cy + 0.5) * width / h.shape[0] - 0.5)
        conf[j] = h[y, x]
    return kp, conf


dev = "cuda" if torch.cuda.is_available() else "cpu"
net = HeatMap_UnrealEgo_Shared(SimpleNamespace(init_ImageNet=False, num_heatmap=15))
weights = torch.load(f"{U.DATA}/models/akada/rw_ft/best_net_HeatMap.pth", map_location="cpu", weights_only=True)
net.load_state_dict({k.replace("_orig_mod.", ""): v for k, v in weights.items()})
net = net.eval().to(dev)
os.makedirs(CACHE, exist_ok=True)
cam_l, cam_r = U.cameras("rw")
rows = []
for name in sys.argv[1:] or U.selected("rw"):
    fn = f"{CACHE}/rw_ft__rw__{name.replace('/', '__')}.npz"
    if not os.path.exists(fn):
        paths = {side: U.frame_paths(name, side) for side in ("left", "right")}
        imgs = {side: torch.stack([image(p) for p in ps]) for side, ps in paths.items()}
        width = Image.open(paths["left"][0]).size[0]
        T = len(paths["left"])
        # kp[delta, view, g]: left joints of frame g and right joints of frame g + delta; 15 joints, no head
        kp = np.full((len(DELTAS), 2, T, 16, 2), np.nan, np.float32)
        conf = np.full((len(DELTAS), 2, T, 16), np.nan, np.float32)
        for di, delta in enumerate(DELTAS):
            g = np.arange(max(0, -delta), min(T, T - delta))
            for b in range(0, len(g), 32):
                gb = g[b:b + 32]
                with torch.no_grad():
                    hm = net(imgs["left"][gb].to(dev), imgs["right"][gb + delta].to(dev)).float().cpu().numpy()
                for h, gi in zip(hm, gb):
                    for view in (0, 1):
                        kp[di, view, gi, 1:], conf[di, view, gi, 1:] = peaks(h[15 * view:15 * view + 15], width)
        np.savez_compressed(fn, kp=kp, conf=conf, deltas=DELTAS)
        print(name, T, "frames", flush=True)

    z = np.load(fn)
    s = U.load("rw", name)
    R, t = U.rig_pose("rw", name)
    gt = make_methods(cam_l, cam_r, R, t, s["uv_l"], s["uv_r"])[0]
    T = len(s["uv_l"])
    for shift in SHIFTS:
        kp, conf = z["kp"][DELTAS == shift][0].astype(float), z["conf"][DELTAS == shift][0]
        ok = np.nan_to_num(conf, nan=0) >= 0.4
        ray = make_methods(cam_l, cam_r, R, t, kp[0], kp[1], ok[0], ok[1])[0]
        g = np.arange(T - shift)
        e_net, e_gt = np.abs(ray.residual(g, g)), np.abs(gt.residual(g, g + shift))
        rows.append(dict(unit=name, shift=shift,
                         net_error=np.median(e_net[ray.valid_l[g] & ray.valid_r[g] & np.isfinite(e_net)]),
                         gt_error=np.median(e_gt[gt.valid_l[g] & gt.valid_r[g + shift] & np.isfinite(e_gt)]),
                         confidence=np.nanmean(conf[:, g].mean(0))))
pd.DataFrame(rows).to_csv(f"{U.RESULTS}/egonet.csv", index=False, float_format="%.4g")

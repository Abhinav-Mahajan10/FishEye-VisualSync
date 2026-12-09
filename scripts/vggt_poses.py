"""Relative poses from VGGT instead of the calibration: on raw fisheye frames, and on 90 and 120 degree
perspective views rectified with the exact lens model (same optical axis, so the reference pose is unchanged).
Harmony4D: one frame of every camera of a subsequence, all pairs. UnrealEgo-RW: 4 stereo frames of a sequence,
the left-to-right poses averaged. Needs github.com/facebookresearch/vggt on PYTHONPATH (VGGT_WEIGHTS: a local
copy of facebook/VGGT-1B). Output: results/vggt_poses.csv
"""
import os
import sys

import cv2
import numpy as np
import pandas as pd
import torch
from scipy.spatial.transform import Rotation
from vggt.models.vggt import VGGT
from vggt.utils.pose_enc import pose_encoding_to_extri_intri

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, unrealego as U  # noqa: E402
from fisheye_sync.cameras import perspective_K  # noqa: E402

SIZE = 518
INPUTS = ["raw", "rect90", "rect120"]
model = VGGT.from_pretrained(os.environ.get("VGGT_WEIGHTS", "facebook/VGGT-1B")).cuda().eval()


def view(img, cam, inp):
    if inp == "raw":
        h, w = img.shape[:2]
        return cv2.resize(img, (SIZE, round(h * SIZE / w / 14) * 14), interpolation=cv2.INTER_AREA)
    n = 2 * SIZE
    u, v = np.meshgrid(np.arange(n) + 0.5, np.arange(n) + 0.5)
    rays = np.stack([u, v, np.ones_like(u)], -1) @ np.linalg.inv(perspective_K(float(inp[4:]), n)).T
    uv = np.nan_to_num(cam.project(rays), nan=-1).astype(np.float32)
    return cv2.resize(cv2.remap(img, uv[..., 0], uv[..., 1], cv2.INTER_LINEAR), (SIZE, SIZE),
                      interpolation=cv2.INTER_AREA)


def extrinsics(images):
    """Camera-from-world (S, 3, 4) of BGR images, in VGGT's frame."""
    x = torch.from_numpy(np.stack(images)[..., ::-1].copy()).permute(0, 3, 1, 2).float().div(255).cuda()
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        extri, _ = pose_encoding_to_extri_intri(model(x)["pose_enc"], x.shape[-2:])
    return extri[0].float().cpu().numpy()


def add(info, R, t, R_ref, t_ref):
    cos = t @ t_ref / np.linalg.norm(t) / np.linalg.norm(t_ref)
    rows.append(dict(info, rot_err_deg=np.degrees(Rotation.from_matrix(R @ R_ref.T).magnitude()),
                     t_err_deg=np.degrees(np.arccos(np.clip(cos, -1, 1))),
                     R=" ".join(f"{x:.8f}" for x in R.ravel()), t=" ".join(f"{x:.8f}" for x in t / np.linalg.norm(t))))


def relative(Ea, Eb):
    """X_b = R X_a + t from two camera-from-world extrinsics."""
    R = Eb[:, :3] @ Ea[:, :3].T
    return R, Eb[:, 3] - R @ Ea[:, 3]


rows = []
only = sys.argv[1:]
os.makedirs(f"{U.RESULTS}/vggt", exist_ok=True)
for sub in H.subsequences():
    if only and sub not in only:
        continue
    rig = H.load_rig(sub)
    cams = sorted(rig)
    frame = sorted(set.intersection(*(set(os.listdir(f"{H.ROOT}/{sub}/exo/{c}/images")) for c in cams)))[0]
    imgs = {c: cv2.imread(f"{H.ROOT}/{sub}/exo/{c}/images/{frame}") for c in cams}
    for inp in INPUTS:
        views = [view(imgs[c], rig[c][0], inp) for c in cams]
        if sub == "06_sword3/001_sword3":
            cv2.imwrite(f"{U.RESULTS}/vggt/h4d_{inp}.jpg", views[0])
        E = extrinsics(views)
        for a in range(len(cams)):
            for b in range(a + 1, len(cams)):
                add(dict(dataset="h4d", unit=sub, input=inp, cam_a=cams[a], cam_b=cams[b]), *relative(E[a], E[b]),
                    *H.relative_pose(rig, cams[a], cams[b]))
cam_l, cam_r = U.cameras("rw")
for name in U.selected("rw"):
    if only and name not in only:
        continue
    paths = {side: U.frame_paths(name, side) for side in ("left", "right")}
    frames = np.linspace(0, len(paths["left"]) - 1, 4).round().astype(int)
    for inp in INPUTS:
        views = [view(cv2.imread(paths[side][i]), cam, inp)
                 for i in frames for side, cam in (("left", cam_l), ("right", cam_r))]
        if name.endswith("seq_3-0-9"):
            cv2.imwrite(f"{U.RESULTS}/vggt/rw_{inp}.jpg", views[0])
        E = extrinsics(views)
        rel = [relative(E[2 * k], E[2 * k + 1]) for k in range(len(frames))]
        R = Rotation.from_matrix([r[0] for r in rel]).mean().as_matrix()
        t = np.mean([r[1] / np.linalg.norm(r[1]) for r in rel], 0)
        add(dict(dataset="rw", unit=name, input=inp, cam_a="left", cam_b="right"), R, t, *U.rig_pose("rw", name))
pd.DataFrame(rows).to_csv(f"{U.RESULTS}/vggt_poses.csv", index=False)

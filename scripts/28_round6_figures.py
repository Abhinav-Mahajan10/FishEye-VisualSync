"""Round 6 figures.
fig_r6_frame.png : one head-mounted stereo frame. Round-5 body joints vs the hand keypoints round 6
                   adds (kept = score >= 3), and for one left hand keypoint its exact epipolar
                   CURVE in the right fisheye image (ray model) vs the straight line the pinhole
                   model predicts.
fig_r6_cost.png  : cost vs candidate offset for one 10-frame snippet, ray objective,
                   round-5 joints (k16) vs + hand keypoints (k65), each indexed to its own median.
"""
import os
import sys

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(__file__))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync.methods import RayTangentSampson  # noqa: E402
from fisheye_sync.geometry import essential, fundamental  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(RESULTS, "round6")
SEQ = "studio/2023_08_23/S9/seq_1-0-0"
KEY = SEQ.replace("/", "__")
BLUE, ORANGE, INK, GREY = "#257de0", "#f47230", "#191919", "#666666"
RW_MAP = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.edgecolor": GREY,
                     "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY})

zl, zr = (np.load(f"{REPO}/data/cache/det133/{KEY}__{s}.npz") for s in ("left", "right"))
cl, cr = cameras("rw")
name = [x for x in data.seq_dirs("rw") if x[0] == SEQ][0][0]
R, t = load_pose("rw", name)


def k16(z):
    kp, sc = z["kp"], z["score_mean"]
    return (np.concatenate([kp[:, [0]], kp[:, [5, 6]].mean(1, keepdims=True), kp[:, RW_MAP]], 1),
            np.concatenate([sc[:, [0]], sc[:, [5, 6]].min(1, keepdims=True), sc[:, RW_MAP]], 1))


# ---------- frame figure: pick the frame with the most hand keypoints kept in both views
hand = np.arange(91, 133)
both = (zl["score_mean"][:, hand] >= 3) & (zr["score_mean"][:, hand] >= 3)
f = int(np.argmax(both.sum(1)))
iml = cv2.cvtColor(cv2.imread(f"{REPO}/data/raw/rw_test_rgb/{SEQ}/fisheye_final_image/camera_left/final_{f}.png"), cv2.COLOR_BGR2RGB)
imr = cv2.cvtColor(cv2.imread(f"{REPO}/data/raw/rw_test_rgb/{SEQ}/fisheye_final_image/camera_right/final_{f}.png"), cv2.COLOR_BGR2RGB)
fig, axs = plt.subplots(1, 2, figsize=(12, 6), dpi=130)
for ax, im, z, side in ((axs[0], iml, zl, "Left camera"), (axs[1], imr, zr, "Right camera")):
    ax.imshow(im); ax.set_axis_off()
    b, bs = k16(z)
    kb = bs[f] >= 3
    ax.scatter(*b[f][kb].T, s=90, facecolors="none", edgecolors="white", linewidths=2.2, zorder=3)
    hk = z["score_mean"][f, hand] >= 3
    ax.scatter(*z["kp"][f, hand][hk].T, s=22, c=ORANGE, edgecolors="white", linewidths=0.6, zorder=4)
# epipolar curve of one left hand keypoint (the most confident one kept in both views)
j = hand[both[f]][np.argmax(zl["score_mean"][f, hand[both[f]]])]
xl = zl["kp"][f, j]
bl = cl.unproject(xl[None])[0]
n = (np.cross(t, R @ bl)); n /= np.linalg.norm(n)          # epipolar plane normal, right frame
u = np.cross(n, [0, 0, 1.0]); u /= np.linalg.norm(u); v = np.cross(n, u)
ang = np.linspace(0, 2 * np.pi, 4000)
dirs = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
uv = cr.project(dirs)
ok = cr.in_image(uv) & (np.degrees(np.arccos(np.clip(dirs[:, 2], -1, 1))) < 90)
uvc = np.where(ok[:, None], uv, np.nan)
axs[1].plot(*uvc.T, color=BLUE, lw=2.4, zorder=5)
F = fundamental(essential(R, t), cl.pinhole_K(), cr.pinhole_K())
a, bb, c = F @ np.array([xl[0], xl[1], 1.0])
xs = np.linspace(0, cr.width, 200); ys = -(a * xs + c) / bb
m = (ys >= 0) & (ys < cr.height)
axs[1].plot(xs[m], ys[m], color="white", lw=4.6, zorder=5)
axs[1].plot(xs[m], ys[m], color=ORANGE, lw=2.4, ls=(0, (6, 3)), zorder=6)
axs[0].scatter(*xl, s=260, facecolors="none", edgecolors=BLUE, linewidths=2.8, zorder=6)
axs[1].scatter(*zr["kp"][f, j], s=260, facecolors="none", edgecolors=BLUE, linewidths=2.8, zorder=6)
fig.subplots_adjust(left=0, right=1, top=1, bottom=0, wspace=0.02)
fig.savefig(f"{OUT}/fig_r6_frame.jpg", pil_kwargs={"quality": 88})
plt.close(fig)
print("frame", f, "keypoint", j, "hand kps kept both views:", int(both[f].sum()))

# ---------- cost curve for one 10-frame snippet where k16 misses and k65 recovers
import pandas as pd  # noqa: E402
zt = np.load(f"{OUT}/offsets_test/{KEY}.npz")
L = pd.DataFrame([l.split("|") for l in zt["labels"]], columns=["kp", "thr", "method", "d", "regime", "start"])
ci, bi = list(zt["costs"]).index("orig"), 0
e = zt["err"][:, ci, bi]
sel = (L.thr == "3") & (L.method == "ray") & (L.regime == "snippet10")
a16 = L[sel & (L.kp == "k16")].assign(e=e[(sel & (L.kp == "k16")).values])
a65 = L[sel & (L.kp == "k65")].assign(e=e[(sel & (L.kp == "k65")).values])
mrg = a16.merge(a65, on=["d", "start"], suffixes=("16", "65"))
pick = mrg[(mrg.e16 >= 2) & (mrg.e65 == 0) & (mrg.d.astype(int) != 0)].iloc[0]
d, a = int(pick.d), int(pick.start)
T, M, N = len(zl["kp"]), 12, 10
li = np.arange(M, T - M)
curves = {}
for kpset in ("k16", "k65"):
    if kpset == "k16":
        UL, SL = k16(zl); UR, SR = k16(zr)
    else:
        idx = list(range(23)) + list(range(91, 133))
        UL, SL, UR, SR = zl["kp"][:, idx], zl["score_mean"][:, idx], zr["kp"][:, idx], zr["score_mean"][:, idx]
    m = RayTangentSampson(cl, cr, R, t).prepare(UL.astype(float), UR.astype(float))
    m.valid_l &= SL >= 3; m.valid_r &= SR >= 3
    cs = []
    for c in range(-15, 16):
        gi = li[a + np.arange(N)]; gk = gi + d - c
        ok = (gk >= M + d) & (gk < T); gi, gk = gi[ok], gk[ok]
        vis = m.valid_l[gi] & m.valid_r[gk]
        r = np.abs(m.residual(gi, gk)[vis])
        cs.append(np.median(r) if r.size else np.nan)
    cs = np.array(cs)
    curves[kpset] = (cs, int(vis.sum()))
import json  # noqa: E402
json.dump({"injected": d, "start": a, "cand": list(range(-15, 16)),
           "k16": [None if not np.isfinite(x) else round(float(x), 3) for x in curves["k16"][0]],
           "k65": [None if not np.isfinite(x) else round(float(x), 3) for x in curves["k65"][0]]},
          open(f"{OUT}/fig_r6_cost.json", "w"))
print("snippet d", d, "start", a, "argmin k16", np.nanargmin(curves["k16"][0]) - 15, "k65", np.nanargmin(curves["k65"][0]) - 15)

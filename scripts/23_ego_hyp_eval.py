"""Offset search with hypothesis-conditioned egocentric joints (21b_ego_hyp.py).

For injected offset d and candidate c (delta = d - c), the joints come from running the stereo
network on exactly the frame pairs (L_g, R_{g+delta}) that the hypothesis proposes. Costs:
  ray / pinhole / rectify : robust (median) epipolar residual of those joints, as before;
  confidence              : no geometry, minus the mean heatmap peak of the two views (control: is
                            the network's own agreement enough to find the offset?).
Observations need heatmap peak >= EGO_THR (default 0.4) in both views and a valid fisheye field.
Regimes: full clips (T - 24), 3- / 10-frame left snippets against the whole right clip (6 random
starts per offset); off-axis bands from the observed joints (larger angle of the two views).
Output: results/stretch/ego_hyp_offsets.csv, ego_hyp_summary.md
"""
import csv
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import make_clips  # noqa: E402

EGO_THR = float(os.environ.get("EGO_THR", 0.4))
VARIANT = os.environ.get("EGO_VARIANT", "rw_ft")
SUF = ("" if EGO_THR == 0.4 else f"_thr{EGO_THR:g}") + ("" if VARIANT == "rw_ft" else f"_{VARIANT}")
CAND = np.arange(-15, 16)
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
M = 12
REPO = os.path.join(os.path.dirname(__file__), "..")
DD, HD = os.path.join(REPO, "data", "cache", "det"), os.path.join(REPO, "data", "cache", "ego_hyp")
cam_l, cam_r = cameras("rw")
METHODS = ["ray", "pinhole", "rectify", "confidence"]
BANDS = {"all": 0, ">=45": 45, ">=60": 60}


def off_axis(cam, uv):
    r = cam.unproject(uv)
    return np.degrees(np.arccos(np.clip(r[..., 2] / np.linalg.norm(r, axis=-1), -1, 1)))


rows, zero = [], {}
rng = np.random.default_rng(0)
for fn in sorted(glob.glob(f"{HD}/{VARIANT}__rw__*.npz")):
    key = os.path.basename(fn)[len(VARIANT) + 2:-4]
    seq = key[4:].replace("__", "/")
    name = [x for x in data.seq_dirs("rw") if x[0] == seq][0][0]
    R, t = load_pose("rw", name, "session")
    z = np.load(fn)
    kp, cf, deltas = z["kp"].astype(float), np.nan_to_num(z["conf"], nan=-1), list(z["deltas"])
    T = kp.shape[2]
    # per delta: residual (T, 16) per method on aligned arrays (index g), visibility, angle, confidence
    pre = {}
    for di, dl in enumerate(deltas):
        UL, UR = kp[di, 0], kp[di, 1]
        VL, VR = cf[di, 0] >= EGO_THR, cf[di, 1] >= EGO_THR
        ang = np.maximum(off_axis(cam_l, UL), off_axis(cam_r, UR))
        g = np.arange(T)
        res = {}
        for m in make_methods(cam_l, cam_r, R, t):
            m.prepare(UL, UR)
            v = m.valid_l & m.valid_r & VL & VR
            r = np.abs(m.residual(g, g)); r[~v | ~np.isfinite(r)] = np.nan
            res[m.name] = r
        c = 0.5 * (cf[di, 0] + cf[di, 1]); c[~(VL & VR)] = np.nan
        res["confidence"] = c
        pre[dl] = (res, ang)

    def cost(method, gi, dl, band):
        res, ang = pre[dl]
        r = res[method][gi]
        r = r[(ang[gi] >= BANDS[band]) & np.isfinite(r)]
        if r.size == 0:
            return np.nan
        return -float(np.mean(r)) if method == "confidence" else float(np.median(r))

    def search(method, gis_by_c, d, band):
        costs = np.array([cost(method, gis_by_c[c], d - c, band) if gis_by_c[c] is not None else np.nan
                          for c in CAND])
        return None if np.all(~np.isfinite(costs)) else int(CAND[np.nanargmin(costs)])

    for d in OFFSETS:
        li, ri = make_clips(T, d, M)
        lo_r, hi_r = M + d, T                       # right clip original range
        full = {}
        for c in CAND:
            gi = li[(li + d - c >= lo_r) & (li + d - c < hi_r)]
            full[c] = gi if len(gi) >= 10 else None
        snips = []
        for N in (3, 10):
            for a in rng.integers(0, len(li) - N, size=6):
                s = {}
                for c in CAND:
                    gi = li[a + np.arange(N)]
                    gi = gi[(gi + d - c >= lo_r) & (gi + d - c < hi_r)]
                    s[c] = gi if len(gi) >= max(2, N // 2) else None
                snips.append((f"snippet{N}", int(a), s))
        for method in METHODS:
            if d == 0 and method != "confidence":
                r = pre[0][0][method][li]
                zero.setdefault(method, []).append(r[np.isfinite(r)])
            for band in BANDS:
                for reg, a, gis in [("full", -1, full)] + snips:
                    est = search(method, gis, d, band)
                    rows.append(dict(seq=seq, method=method, regime=reg, band=band, injected=d, start=a,
                                     estimate=est, error=np.nan if est is None else abs(est - d)))
    print(seq, T, flush=True)

with open(f"{RESULTS}/stretch/ego_hyp_offsets{SUF}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

import pandas as pd  # noqa: E402
d = pd.DataFrame(rows); d["exact"] = d.error == 0; d["w1"] = d.error <= 1
out = [f"# Hypothesis-conditioned egocentric joints, UnrealEgo-RW ({d.seq.nunique()} sequences, network {VARIANT})\n",
       f"Exact / within ±1 frame (mean |error|). Heatmap peak >= {EGO_THR:g}. `confidence` = no geometry, "
       "network agreement only.\n",
       "| regime | off-axis band | ray | pinhole | rectify | confidence only | trials per method |",
       "|---|---|---|---|---|---|---|"]
for reg in ["full", "snippet10", "snippet3"]:
    for band in BANDS:
        g = d[(d.regime == reg) & (d.band == band)]
        cells = [f"{100 * g[g.method == m].exact.mean():.0f} / {100 * g[g.method == m].w1.mean():.0f} % "
                 f"({g[g.method == m].error.mean():.2f})" for m in METHODS]
        out.append(f"| {reg} | {band} | " + " | ".join(cells) + f" | {len(g[g.method == 'ray'])} |")
out += ["\n## Zero-offset |residual| at the true hypothesis (px; median / p90 / n)\n"]
for m, v in zero.items():
    v = np.concatenate(v)
    out.append(f"- {m}: {np.median(v):.3g} / {np.percentile(v, 90):.3g} / {len(v)}")
out += ["\n## Per sequence (full clips, all observations, exact %)\n", "| sequence | " + " | ".join(METHODS) + " |",
        "|---|" + "---|" * len(METHODS)]
g = d[(d.regime == "full") & (d.band == "all")]
for s, gs in g.groupby("seq"):
    out.append(f"| {s} | " + " | ".join(f"{100 * gs[gs.method == m].exact.mean():.0f}" for m in METHODS) + " |")
txt = "\n".join(out)
open(f"{RESULTS}/stretch/ego_hyp_summary{SUF}.md", "w").write(txt)
print(txt)

"""Offset recovery on head-mounted fisheye video with the egocentric heatmap joints (21_ego_heatmaps.py).

Sources per RW sequence (left/right rig, per-session pose):
  ego_<variant>_<pairing> : 2D joints from the UnrealEgo authors' heatmap network
                            (pairings shuffle / self are sync-free; sync LEAKS and is reported
                            only as a reference)
  rtmw                    : the off-the-shelf detector from round 4 (if detected)
  gt                      : projected GT joints
An observation is used if its confidence is >= the threshold (ego: heatmap peak >= EGO_THR,
default 0.4; rtmw: score >= 3) and it is inside the valid fisheye field.
Regimes: full clips (T - 24), 3- and 10-frame snippets against the whole right clip (6 random
starts per offset). Off-axis subsets: only correspondences whose larger off-axis angle (from
the observed points, not GT) is >= 45° or >= 60°.
Output: results/stretch/ego_offsets.csv, ego_summary.md
"""
import csv
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import cost_curve, estimate_offset, make_clips, robust_cost  # noqa: E402

EGO_THR = float(os.environ.get("EGO_THR", 0.4))
RTMW_THR = float(os.environ.get("RTMW_THR", 3))
ONLY = os.environ.get("SOURCES")            # optional comma list, e.g. "rtmw" for a quick rerun
SUF = ("" if EGO_THR == 0.4 else f"_thr{EGO_THR:g}") + ("" if RTMW_THR == 3 else f"_rtmw{RTMW_THR:g}") + \
      ("" if not ONLY else "_" + ONLY.replace(",", "-"))
CAND = np.arange(-15, 16)
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
M = 12
REPO = os.path.join(os.path.dirname(__file__), "..")
DD, ED = os.path.join(REPO, "data", "cache", "det"), os.path.join(REPO, "data", "cache", "ego")
cam_l, cam_r = cameras("rw")


def off_axis(cam, uv):
    r = cam.unproject(uv)
    return np.degrees(np.arccos(np.clip(r[..., 2] / np.linalg.norm(r, axis=-1), -1, 1)))


def cost_at(m, gi, gk, band_mask):
    vis = m.valid_l[gi] & m.valid_r[gk] & band_mask(gi, gk)
    r = m.residual(gi, gk)[vis]
    return robust_cost(r[np.isfinite(r)], "median")


rows, zero, kerr = [], {}, {}
rng = np.random.default_rng(0)
keys = sorted({os.path.basename(f)[3:-4].rsplit("__", 1)[0] for f in glob.glob(f"{DD}/gt_rw__*")})
for key in keys:
    seq = key[4:].replace("__", "/")
    name = [x for x in data.seq_dirs("rw") if x[0] == seq][0][0]
    R, t = load_pose("rw", name, "session")
    gl, gr = (np.load(f"{DD}/gt_{key}__{s}.npz")["uv"] for s in ("left", "right"))
    T = len(gl)
    ones = np.ones(gl.shape[:2], bool)
    src = {"gt": (gl, gr, ones, ones)}
    for f in sorted(glob.glob(f"{ED}/*__{key}.npz")):
        tag = "ego_" + os.path.basename(f).split("__")[0]
        z = np.load(f)
        kp, cf = z["kp"], np.nan_to_num(z["conf"], nan=-1)
        src[tag] = (kp[0], kp[1], cf[0] >= EGO_THR, cf[1] >= EGO_THR)
    if all(os.path.exists(f"{DD}/det_{key}__{s}.npz") for s in ("left", "right")):
        dl, dr = (np.load(f"{DD}/det_{key}__{s}.npz") for s in ("left", "right"))
        src["rtmw"] = (dl["kp"], dr["kp"], dl["score"] >= RTMW_THR, dr["score"] >= RTMW_THR)
    if ONLY:
        src = {k: v for k, v in src.items() if k in ONLY.split(",")}
    for source, (UL, UR, VL, VR) in src.items():
        for (side, U, G) in (("left", UL, gl), ("right", UR, gr)):
            e = np.linalg.norm(U - G, axis=-1)
            V = VL if side == "left" else VR
            for j, ty in enumerate(data.JOINT_TYPES16):
                kerr.setdefault((source, ty), []).append(e[:, j][V[:, j] & np.isfinite(e[:, j])])
        ms = []
        for m in make_methods(cam_l, cam_r, R, t):
            m.prepare(UL, UR); m.valid_l &= VL; m.valid_r &= VR; ms.append(m)
        ang_l, ang_r = off_axis(cam_l, UL), off_axis(cam_r, UR)
        bands = {"all": lambda gi, gk: True,
                 ">=45": lambda gi, gk: np.maximum(ang_l[gi], ang_r[gk]) >= 45,
                 ">=60": lambda gi, gk: np.maximum(ang_l[gi], ang_r[gk]) >= 60}
        for d in OFFSETS:
            li, ri = make_clips(T, d, M)
            starts = {N: rng.integers(0, len(li) - N, size=6) for N in (3, 10)}
            for m in ms:
                if d == 0:
                    r = m.residual(li, li)[m.valid_l[li] & m.valid_r[li]]
                    zero.setdefault((source, m.name), []).append(np.abs(r[np.isfinite(r)]))
                for band, bm in bands.items():
                    costs = []
                    for c in CAND:                     # full clips, same pairing as cost_curve
                        i = np.arange(len(li)); k = i - c
                        ok = (k >= 0) & (k < len(ri))
                        costs.append(cost_at(m, li[i[ok]], ri[k[ok]], bm) if ok.sum() >= 10 else np.nan)
                    est = estimate_offset(np.array(costs), CAND)
                    rows.append(dict(seq=seq, source=source, method=m.name, regime="full", band=band, injected=d,
                                     start=-1, estimate=est, error=np.nan if est is None else abs(est - d)))
                    for N, ss in starts.items():
                        for a in ss:
                            costs = []
                            for c in CAND:
                                gi = li[a + np.arange(N)]; gk = gi + d - c
                                ok = (gk >= M + d) & (gk < T)
                                costs.append(cost_at(m, gi[ok], gk[ok], bm) if ok.sum() >= max(2, N // 2) else np.nan)
                            est = estimate_offset(np.array(costs), CAND)
                            rows.append(dict(seq=seq, source=source, method=m.name, regime=f"snippet{N}", band=band,
                                             injected=d, start=int(a), estimate=est,
                                             error=np.nan if est is None else abs(est - d)))
    print(seq, T, "frames,", ", ".join(src), flush=True)

with open(f"{RESULTS}/stretch/ego_offsets{SUF}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)

import pandas as pd  # noqa: E402
d = pd.DataFrame(rows); d["exact"] = d.error == 0; d["w1"] = d.error <= 1   # no estimate counts as failure
n_seq = d.seq.nunique()
out = [f"# Head-mounted fisheye (UnrealEgo-RW, {n_seq} sequences): egocentric heatmap joints\n",
       f"Exact / within ±1 frame (mean |error| in frames). Ego confidence >= {EGO_THR:g}; rtmw score >= {RTMW_THR:g}. "
       "`sync` pairing leaks the true synchronisation into the joints and is a reference only.\n",
       "| source | regime | off-axis band | ray | pinhole | rectify | trials per method |", "|---|---|---|---|---|---|---|"]
order = ["gt"] + sorted(s for s in d.source.unique() if s.startswith("ego") and "sync" not in s) + \
        sorted(s for s in d.source.unique() if "sync" in s) + (["rtmw"] if "rtmw" in set(d.source) else [])
for src in order:
    for reg in ["full", "snippet10", "snippet3"]:
        for band in ["all", ">=45", ">=60"]:
            g = d[(d.source == src) & (d.regime == reg) & (d.band == band)]
            if g.empty:
                continue
            cells = [f"{100 * g[g.method == m].exact.mean():.0f} / {100 * g[g.method == m].w1.mean():.0f} % "
                     f"({g[g.method == m].error.mean():.2f})" for m in ["ray", "pinhole", "rectify"]]
            out.append(f"| {src} | {reg} | {band} | " + " | ".join(cells) + f" | {len(g[g.method == 'ray'])} |")
out += ["\n## Zero-offset |residual| (px; median / p90; pairs)\n"]
for (src, m), v in sorted(zero.items()):
    v = np.concatenate(v)
    if len(v):
        out.append(f"- {src} {m}: {np.median(v):.3g} / {np.percentile(v, 90):.3g} ({len(v)})")
out += ["\n## 2D distance from projected GT joints, kept observations (px on 872 px images; median / p90 / n)\n",
        "| source | " + " | ".join(dict.fromkeys(data.JOINT_TYPES16)) + " |",
        "|---|" + "---|" * len(dict.fromkeys(data.JOINT_TYPES16))]
for src in order:
    cells = []
    for ty in dict.fromkeys(data.JOINT_TYPES16):
        v = np.concatenate(kerr.get((src, ty), [np.array([])]))
        cells.append(f"{np.median(v):.0f} / {np.percentile(v, 90):.0f} / {len(v)}" if len(v) else "–")
    out.append(f"| {src} | " + " | ".join(cells) + " |")
txt = "\n".join(out)
open(f"{RESULTS}/stretch/ego_summary{SUF}.md", "w").write(txt)
print(txt)

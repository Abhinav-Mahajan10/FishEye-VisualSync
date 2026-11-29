"""Round 6, step 2: offset search with (a) all confident whole-body keypoints and (b) the
covariance-weighted Sampson errors of fisheye_sync/weighted.py, on head-mounted RW video.

Protocol = round 5 (scripts/22_ego_eval.py): 13 injected offsets, candidates ±15, full clips
(T - 24) and 3- / 10-frame left snippets against the whole right clip, off-axis bands from the
observed points (all, >=45°, >=60°), per-session pose. On the 12 round-5 sequences the snippet
starts are read from round 5's rtmw rows (results/stretch/ego_offsets.csv), so every trial here
is the exact trial round 5 scored.

Configurations (per method: ray / pinhole / rectify):
  kp     k16 = round 5's 16-joint mapping of RTMW;  k65 = RTMW body + feet (0-22) + both hands
         (91-132), no face (it is not in view of a head-mounted downward camera)
  thr    RTMW score cut (mean of the x/y SimCC peaks = what round 5 ran with; its per-joint kept
         counts match round 5 to within 0.3 %): 2 or 3
  cost   orig        the method's own residual + median  (round 5, unchanged)
         u_med       uniform weights, median            (= orig for ray/pinhole)
         u_tls<s>x<τ> uniform, truncated least squares mean(min((e/s)², τ²)), s px, τ
         w<s0>_med / w<s0>_tls<τ>  covariance-weighted, Σ = diag(σ_x², σ_y²) + s0² I
Output: results/round6/offsets_<split>/<seq key>.npz (errors per config) — aggregated by 27_report.py
Usage:  python 26_eval_weighted.py test|tune [n_procs]
"""
import glob
import json
import os
import sys
import zlib
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from common import RESULTS, cameras, data, load_pose  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402
from fisheye_sync.search import make_clips  # noqa: E402
from fisheye_sync import weighted as W  # noqa: E402

SPLIT = sys.argv[1]
NPROC = int(sys.argv[2]) if len(sys.argv) > 2 else 18
REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DET = os.path.join(REPO, "data", "cache", "det133")
OUT = os.path.join(RESULTS, "round6", f"offsets_{SPLIT}")
os.makedirs(OUT, exist_ok=True)
SEQS = json.load(open(os.path.join(RESULTS, "round6", "sequences.json")))[SPLIT]

CAND = np.arange(-15, 16)
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
M = 12
RW_MAP = [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 20]
K65 = list(range(23)) + list(range(91, 133))
BANDS = {"all": 0.0, ">=45": 45.0, ">=60": 60.0}
S0 = [2.0, 5.0, 10.0, 20.0]          # px floors for the weighted family
TAU = [1.0, 2.0, 3.0]                # truncation in standard deviations
U_SCALE = [2.0, 5.0, 10.0, 20.0]     # px scale for the uniform TLS family


def cost_names():
    n = ["orig", "u_med"] + [f"u_tls{s:g}x{t:g}" for s in U_SCALE for t in TAU]
    for s0 in S0:
        n += [f"w{s0:g}_med"] + [f"w{s0:g}_tls{t:g}" for t in TAU]
    return n


COSTS = cost_names()


def keypoints(z, kpset):
    kp, sc, sg = z["kp"].astype(float), z["score_mean"].astype(float), z["sig"].astype(float)
    if kpset == "k65":
        return kp[:, K65], sc[:, K65], sg[:, K65]
    k = np.concatenate([kp[:, [0]], kp[:, [5, 6]].mean(1, keepdims=True), kp[:, RW_MAP]], 1)
    s = np.concatenate([sc[:, [0]], sc[:, [5, 6]].min(1, keepdims=True), sc[:, RW_MAP]], 1)
    g = np.concatenate([sg[:, [0]], np.sqrt((sg[:, [5]] ** 2 + sg[:, [6]] ** 2) / 4), sg[:, RW_MAP]], 1)
    return k, s, g


def off_axis(cam, uv):
    r = cam.unproject(uv)
    return np.degrees(np.arccos(np.clip(r[..., 2] / np.linalg.norm(r, axis=-1), -1, 1)))


def all_costs(m, gi, gk, extra):
    """Cost of every configuration and band for the pairing (gi, gk). Returns (n_cost, n_band)."""
    out = np.full((len(COSTS), len(BANDS)), np.nan)
    vis = m.valid_l[gi] & m.valid_r[gk]
    if not vis.any():
        return out
    ang = np.maximum(extra["ang_l"][gi], extra["ang_r"][gk])
    f, gl, gr = W.parts(m, gi, gk)
    e_orig = m.residual(gi, gk)
    e_u = W.unweighted_residual(f, gl, gr)
    e_w = [W.weighted_residual(f, gl, gr, extra["var_l"][gi] + s0 ** 2, extra["var_r"][gk] + s0 ** 2) for s0 in S0]
    for b, lo in enumerate(BANDS.values()):
        mk = vis & (ang >= lo)
        if not mk.any():
            continue
        ok = mk & np.isfinite(e_orig)
        c = [np.median(np.abs(e_orig[ok])) if ok.any() else np.nan]
        ok = mk & np.isfinite(e_u)
        a = np.abs(e_u[ok])
        if a.size:
            c.append(np.median(a))
            for s in U_SCALE:
                for t in TAU:
                    c.append(np.mean(np.minimum((a / s) ** 2, t * t)))
        else:
            c += [np.nan] * (1 + len(U_SCALE) * len(TAU))
        for ew in e_w:
            ok = mk & np.isfinite(ew)
            a = np.abs(ew[ok])
            if a.size:
                c.append(np.median(a))
                c += [np.mean(np.minimum(a ** 2, t * t)) for t in TAU]
            else:
                c += [np.nan] * (1 + len(TAU))
        out[:, b] = c
    return out


def argmin_err(costs, d):
    """costs (n_cand, n_cost, n_band) -> |estimate - d|, NaN where every candidate is NaN."""
    allnan = np.all(~np.isfinite(costs), 0)
    est = CAND[np.argmin(np.where(np.isfinite(costs), costs, np.inf), 0)]
    return np.where(allnan, np.nan, np.abs(est - d).astype(float))


def snippet_starts(seq, T):
    """Round-5 starts for the 12 evaluation sequences; seeded random starts otherwise."""
    st = {}
    if SPLIT == "test":
        import pandas as pd
        r = pd.read_csv(os.path.join(RESULTS, "stretch", "ego_offsets.csv"))
        r = r[(r.seq == seq) & (r.source == "rtmw") & (r.method == "ray") & (r.band == "all")]
        for d in OFFSETS:
            for N in (3, 10):
                st[(d, N)] = r[(r.injected == d) & (r.regime == f"snippet{N}")].start.to_numpy()
                assert len(st[(d, N)]) == 6, (seq, d, N)
    else:
        rng = np.random.default_rng(zlib.crc32(seq.encode()))
        for d in OFFSETS:
            n = T - 2 * M
            for N in (3, 10):
                st[(d, N)] = rng.integers(0, n - N, size=6)
    return st


def run(seq):
    key = seq.replace("/", "__")
    out = os.path.join(OUT, key + ".npz")
    if os.path.exists(out):
        return seq
    name = [x for x in data.seq_dirs("rw") if x[0] == seq][0][0]
    R, t = load_pose("rw", name, "session")
    cam_l, cam_r = cameras("rw")
    zl, zr = (np.load(os.path.join(DET, f"{key}__{s}.npz")) for s in ("left", "right"))
    T = len(zl["kp"])
    starts = snippet_starts(seq, T)
    res, labels = [], []
    for kpset in ("k16", "k65"):
        UL, SL, GL = keypoints(zl, kpset)
        UR, SR, GR = keypoints(zr, kpset)
        extra = dict(ang_l=off_axis(cam_l, UL), ang_r=off_axis(cam_r, UR), var_l=GL ** 2, var_r=GR ** 2)
        for thr in (2.0, 3.0):
            for m in make_methods(cam_l, cam_r, R, t):
                m.prepare(UL, UR)
                if m.name == "rectify":
                    W.prepare_rectify_jacobians(m, UL, UR)
                m.valid_l = m.valid_l & (SL >= thr)
                m.valid_r = m.valid_r & (SR >= thr)
                for d in OFFSETS:
                    li, ri = make_clips(T, d, M)
                    trials = [("full", -1)] + [(f"snippet{N}", int(a)) for N in (10, 3) for a in starts[(d, N)]]
                    for regime, a in trials:
                        cc = []
                        for c in CAND:
                            if regime == "full":
                                i = np.arange(len(li)); k = i - c
                                ok = (k >= 0) & (k < len(ri))
                                gi, gk, need = li[i[ok]], ri[k[ok]], 10
                            else:
                                N = int(regime[7:])
                                gi = li[a + np.arange(N)]; gk = gi + d - c
                                ok = (gk >= M + d) & (gk < T)
                                gi, gk, need = gi[ok], gk[ok], max(2, N // 2)
                            cc.append(all_costs(m, gi, gk, extra) if len(gi) >= need
                                      else np.full((len(COSTS), len(BANDS)), np.nan))
                        res.append(argmin_err(np.array(cc), d))
                        labels.append(f"{kpset}|{thr:g}|{m.name}|{d}|{regime}|{a}")
    np.savez_compressed(out, err=np.array(res, np.float32), labels=np.array(labels),
                        costs=np.array(COSTS), bands=np.array(list(BANDS)))
    return seq


if __name__ == "__main__":
    with Pool(min(NPROC, len(SEQS))) as p:
        for s in p.imap_unordered(run, SEQS):
            print("done", s, flush=True)

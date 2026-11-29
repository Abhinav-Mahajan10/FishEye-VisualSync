"""Round 6, step 3: choose each method's configuration on the 6 TUNING sequences, then report it on
the 12 round-5 TEST sequences, with ablations and a paired per-sequence comparison.

Selection score (tuning split only) = mean exact-recovery rate over the 9 cells
{full, snippet10, snippet3} x {all, >=45, >=60}. Each method (ray / pinhole / rectify) gets its
own tuned configuration, so the baselines get the same help as ours.
Output: results/round6/summary.md
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from common import RESULTS  # noqa: E402

D = os.path.join(RESULTS, "round6")
REG, BANDS, METHODS = ["full", "snippet10", "snippet3"], ["all", ">=45", ">=60"], ["ray", "pinhole", "rectify"]


def load(split):
    rows = []
    for f in sorted(glob.glob(f"{D}/offsets_{split}/*.npz")):
        z = np.load(f)
        err, costs, bands = z["err"], list(z["costs"]), list(z["bands"])
        L = pd.DataFrame([l.split("|") for l in z["labels"]], columns=["kp", "thr", "method", "d", "regime", "start"])
        L["seq"] = os.path.basename(f)[:-4].replace("__", "/")
        for ci, c in enumerate(costs):
            for bi, b in enumerate(bands):
                x = L.copy(); x["cost"] = c; x["band"] = b; x["err"] = err[:, ci, bi]
                rows.append(x)
    d = pd.concat(rows, ignore_index=True)
    d["exact"] = d.err == 0          # no estimate (NaN) counts as failure, as in round 5
    d["w1"] = d.err <= 1
    return d


def cell_table(d):
    """exact rate per (config, method, regime, band), config = (kp, thr, cost)."""
    return d.groupby(["kp", "thr", "cost", "method", "regime", "band"]).exact.mean()


tune, test = load("tune"), load("test")
print("trials:", len(tune), len(test), "sequences:", tune.seq.nunique(), test.seq.nunique())
ct = cell_table(tune).unstack(["regime", "band"])
score = ct.mean(1)                                  # selection score per (kp, thr, cost, method)

FAM = {"round 5 (k16, score>=3, own residual, median)": lambda k, t, c: k == "k16" and t == "3" and c == "orig",
       "+ hand keypoints (k65, own residual, median)": lambda k, t, c: k == "k65" and c == "orig",
       "+ weighting only (k16, weighted cost)": lambda k, t, c: k == "k16" and c.startswith("w"),
       "+ hand keypoints + uniform robust cost (k65, u_*)": lambda k, t, c: k == "k65" and c.startswith("u"),
       "A: hand keypoints + weighting (k65, weighted cost)": lambda k, t, c: k == "k65" and c.startswith("w")}
chosen = {}
for fam, ok in FAM.items():
    for m in METHODS:
        s = score[[ok(k, t, c) and mm == m for (k, t, c, mm) in score.index]]
        chosen[(fam, m)] = s.idxmax()[:3]

out = ["# Round 6: whole-body keypoints + covariance-weighted Sampson (head-mounted RW video)\n",
       "Configuration per row and method chosen on the 6 tuning sequences only "
       "(selection score = mean exact over the 9 regime x band cells); numbers are on the 12 "
       "round-5 test sequences with round 5's snippet starts. Exact / within ±1 %.\n"]
te = test.set_index(["kp", "thr", "cost", "method"]).sort_index()


def rate(cfg, m, reg, band, col="exact"):
    g = te.loc[cfg + (m,)]
    g = g[(g.regime == reg) & (g.band == band)]
    return 100 * g[col].mean(), g


for reg in REG:
    out += [f"\n## {reg}\n", "| configuration | band | ray | pinhole | rectify |", "|---|---|---|---|---|"]
    for fam in FAM:
        for band in BANDS:
            cells = []
            for m in METHODS:
                e, _ = rate(chosen[(fam, m)], m, reg, band)
                w, _ = rate(chosen[(fam, m)], m, reg, band, "w1")
                cells.append(f"{e:.1f} / {w:.0f}")
            out.append(f"| {fam} | {band} | " + " | ".join(cells) + " |")

out += ["\n## Chosen configurations (kp, score cut, cost)\n"]
for fam in FAM:
    out.append(f"- {fam}: " + "; ".join(f"{m} = {chosen[(fam, m)]}" for m in METHODS))

# paired comparison: A (ray) against round-5 ray and against each tuned baseline, per sequence
rng = np.random.default_rng(0)


def per_seq(cfg, m, reg, band):
    _, g = rate(cfg, m, reg, band)
    return g.groupby("seq").exact.mean()


A = "A: hand keypoints + weighting (k65, weighted cost)"
R5 = "round 5 (k16, score>=3, own residual, median)"
comps = [("A ray vs round-5 ray", (A, "ray"), (R5, "ray")),
         ("A ray vs A pinhole", (A, "ray"), (A, "pinhole")),
         ("A ray vs A rectify", (A, "ray"), (A, "rectify")),
         ("A ray vs best-tuned pinhole (k65 uniform)", (A, "ray"), ("+ hand keypoints + uniform robust cost (k65, u_*)", "pinhole")),
         ("A ray vs best-tuned rectify (k65 uniform)", (A, "ray"), ("+ hand keypoints + uniform robust cost (k65, u_*)", "rectify"))]
out += ["\n## Paired per-sequence comparison (exact-recovery points, mean over sequences, 95 % sequence bootstrap, wins / losses)\n",
        "| comparison | regime | band | difference | wins / losses |", "|---|---|---|---|---|"]
for name, (fa, ma), (fb, mb) in comps:
    for reg in REG:
        for band in BANDS:
            a = per_seq(chosen[(fa, ma)], ma, reg, band)
            b = per_seq(chosen[(fb, mb)], mb, reg, band)
            diff = 100 * (a - b.reindex(a.index)).to_numpy()
            bs = [rng.choice(diff, len(diff)).mean() for _ in range(5000)]
            lo, hi = np.percentile(bs, [2.5, 97.5])
            out.append(f"| {name} | {reg} | {band} | {diff.mean():+.1f} [{lo:+.1f}, {hi:+.1f}] | "
                       f"{(diff > 0).sum()} / {(diff < 0).sum()} |")

out += ["\n## Tuning-split selection scores (top 5 per method)\n"]
for m in METHODS:
    s = score[[mm == m for (_, _, _, mm) in score.index]].sort_values(ascending=False).head(5)
    out += [f"- {m}: " + "; ".join(f"{k[:3]} {100 * v:.1f}" for k, v in s.items())]
txt = "\n".join(out)
open(f"{D}/summary.md", "w").write(txt)
print(txt)

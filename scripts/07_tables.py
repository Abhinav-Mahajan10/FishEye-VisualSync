"""Markdown tables from the experiment CSVs -> results/tables.md"""
import pandas as pd

from common import RESULTS

NAMES = {"ray": "ray + tangent Sampson (ours)", "pinhole": "pinhole Sampson on distorted pixels",
         "rectify": "rectify 120° + Sampson"}
out = ["# Offset recovery tables\n"]


def table(df, title):
    out.append(f"\n### {title}\n")
    out.append("| method | robust cost | trials | exact recovery | within ±1 | mean err (frames) | median err (frames) |")
    out.append("|---|---|---|---|---|---|---|")
    for (m, r), g in df.groupby(["method", "robust"], sort=False):
        e = g.error
        out.append(f"| {NAMES[m]} | {r} | {len(e)} | {100 * (e == 0).mean():.1f} % | "
                   f"{100 * (e <= 1).mean():.1f} % | {e.mean():.3f} | {e.median():.0f} |")


for ds, label in [("ue2", "UnrealEgo2"), ("rw", "UnrealEgo-RW")]:
    d = pd.read_csv(f"{RESULTS}/offsets_{ds}.csv")
    d["method"] = pd.Categorical(d.method, ["ray", "pinhole", "rectify"]); d = d.sort_values(["method", "robust"])
    n_seq, offs = d.seq.nunique(), sorted(d.injected.unique())
    out.append(f"\n## {label}: {n_seq} sequences x {len(offs)} injected offsets {offs}, search ±15, "
               "clips of T-24 frames\n")
    for (js, pm), g in d.groupby(["joints", "pose"], sort=False):
        t = f"{label}, {'16 benchmark joints' if str(js) == '16' else 'all 87 joints'}"
        if ds == "rw":
            t += ", per-session rig pose" if pm == "session" else ", one pooled rig pose (~1-2° off per session)"
        table(g, t)

h = pd.read_csv(f"{RESULTS}/hard.csv")
out.append("\n## Extra: 10/5/3-frame snippet aligned against the whole other stream (median cost)\n")
out.append("Offsets ±1, ±3, ±8; 8 random snippet starts per sequence; 16 joints; per-session pose. "
           "'>60°' keeps only observations more than 60° off the optical axis in both views. "
           "A trial with no usable observations counts as a failure.\n")
out.append("| dataset | observations | noise σ (px) | snippet N | ray | pinhole | rectify |")
out.append("|---|---|---|---|---|---|---|")
for (ds, sub, sg, N), g in h.groupby(["dataset", "subset", "sigma", "N"]):
    r = {m: f"{100 * (gg.error == 0).mean():.0f} %" for m, gg in g.groupby("method")}
    out.append(f"| {ds} | {'all' if sub == 'all' else '>60° only'} | {sg:g} | {N} | {r['ray']} | {r['pinhole']} | {r['rectify']} |")

n = pd.read_csv(f"{RESULTS}/noise.csv")
out.append("\n## Extra: full clips with Gaussian pixel noise on the annotations (median cost, 16 joints, 3 seeds)\n")
out.append("| dataset | σ (px) | ray | pinhole | rectify |")
out.append("|---|---|---|---|---|")
for (ds, sg), g in n.groupby(["dataset", "sigma"]):
    r = {m: f"{100 * (gg.error == 0).mean():.1f} %" for m, gg in g.groupby("method")}
    out.append(f"| {ds} | {sg:g} | {r['ray']} | {r['pinhole']} | {r['rectify']} |")
txt = "\n".join(out)
open(f"{RESULTS}/tables.md", "w").write(txt)
print(txt)

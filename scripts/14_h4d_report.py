"""Tables + figure for Harmony4D -> results/h4d.md, results/fig_h4d.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import RESULTS  # noqa: E402

STYLE = {"ray": dict(color="#257de0", marker="o", ls="-", label="ray + tangent Sampson (ours)", hatch=None),
         "pinhole": dict(color="#f47230", marker="s", ls="--", label="pinhole Sampson on distorted pixels", hatch="//"),
         "rectify": dict(color="#00b894", marker="^", ls=":", label="rectify to 120° view + Sampson", hatch="..")}
BINS = ["0-45", "45-90", "90-135", "135-180"]
TXT, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#999999"})

p = pd.read_csv(f"{RESULTS}/h4d_pairs.csv")
z = pd.read_csv(f"{RESULTS}/h4d_zero.csv")
o = pd.read_csv(f"{RESULTS}/h4d_offsets.csv"); o["exact"] = o.error == 0
s = pd.read_csv(f"{RESULTS}/h4d_snippets.csv"); s["exact"] = s.error == 0
out = ["# Harmony4D: wide-baseline rotated GoPro fisheye pairs\n",
       f"{p['sub'].nunique()} test subsequences (>= 64 frames, first 400 frames used), {len(p)} camera pairs. "
       "Correspondences = provided 3D joints (2 people x COCO-17) projected through the provided "
       "OPENCV_FISHEYE calibrations; the dataset is synchronised, so the true offset is 0 before injection.\n",
       "## Pairs\n", "| axis-angle bin | pairs | median baseline (COLMAP units, ~1.84 per m) | median co-visibility | median off-axis angle of joints |",
       "|---|---|---|---|---|"]
for b in BINS:
    g = p[p.bin == b]
    out.append(f"| {b}° | {len(g)} | {g.baseline_colmap.median():.2f} | {g.covis.median():.2f} | "
               f"{np.median(np.r_[g.median_offaxis_a, g.median_offaxis_b]):.1f}° |")
out += ["\n## Zero-offset |residual| (px, clean): median over pairs of the per-pair median\n",
        "| bin | ray | pinhole | rectify | rectify keeps |", "|---|---|---|---|---|"]
for b in BINS:
    g = z[(z.bin == b) & (z.sigma == 0)]
    r = g.groupby("method").med.median(); k = g[g.method == "rectify"].kept_frac.median()
    out.append(f"| {b}° | {r['ray']:.2g} | {r['pinhole']:.2f} | {r['rectify']:.2g} | {100 * k:.1f} % |")
for sig in sorted(o.sigma.unique()):
    out += [f"\n## Full clips, injected offsets {sorted(o.injected.unique())}, search ±15, noise σ = {sig:g} px\n",
            "| bin | cost | trials | ray exact / mean err | pinhole exact / mean err | rectify exact / mean err |",
            "|---|---|---|---|---|---|"]
    for robust in ["median", "huber"]:
        for b in BINS + ["all"]:
            g = o[(o.sigma == sig) & (o.robust == robust) & ((o.bin == b) | (b == "all"))]
            cells = []
            for m in ["ray", "pinhole", "rectify"]:
                gm = g[g.method == m]
                cells.append(f"{100 * gm.exact.mean():.1f} % / {gm.error.mean():.2f}")
            out.append(f"| {b} | {robust} | {len(g) // 3} | " + " | ".join(cells) + " |")
out += ["\n## Short snippets (left snippet of N frames vs whole right stream, offsets ±1, ±3, ±8), exact recovery\n",
        "| σ (px) | N | bin | ray | pinhole | rectify |", "|---|---|---|---|---|---|"]
for (sig, N), g0 in s.groupby(["sigma", "N"]):
    for b in BINS + ["all"]:
        g = g0[(g0.bin == b) | (b == "all")]
        r = {m: 100 * gg.exact.mean() for m, gg in g.groupby("method")}
        out.append(f"| {sig:g} | {N} | {b} | {r['ray']:.0f} % | {r['pinhole']:.0f} % | {r['rectify']:.0f} % |")
txt = "\n".join(out)
open(f"{RESULTS}/h4d.md", "w").write(txt)
print(txt)

fig, axes = plt.subplots(1, 3, figsize=(15, 3.9), constrained_layout=True, sharey=True)
panels = [("full clips, median cost, clean", o[(o.sigma == 0) & (o.robust == "median")]),
          ("10-frame snippets, clean", s[(s.sigma == 0) & (s.N == 10)]),
          ("10-frame snippets, σ = 3 px", s[(s.sigma == 3) & (s.N == 10)])]
for ax, (title, g) in zip(axes, panels):
    x = np.arange(len(BINS)); w = 0.26
    for k, (m, st) in enumerate(STYLE.items()):
        vals = [g[(g.bin == b) & (g.method == m)].exact.mean() for b in BINS]
        bars = ax.bar(x + (k - 1) * w, vals, w - 0.03, color=st["color"], hatch=st["hatch"], edgecolor="white",
                      lw=0, label=st["label"])
        for bb, v in zip(bars, vals):
            ax.text(bb.get_x() + bb.get_width() / 2, v + 0.015, f"{100 * v:.0f}", ha="center", fontsize=8, color=TXT)
    ax.set_xticks(x, [f"{b}°" for b in BINS]); ax.set_xlabel("angle between the two cameras' optical axes")
    ax.set_title(f"Harmony4D: {title}", fontsize=10, loc="left", color=TXT)
    ax.set_ylim(0, 1.1); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
axes[0].set_ylabel("exact recovery rate")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="outside lower center", ncol=3, frameon=False)
fig.savefig(f"{RESULTS}/fig_h4d.png", dpi=140)
print("wrote fig_h4d.png")

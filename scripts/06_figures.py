"""Figures: cost vs candidate offset (one sequence per dataset) and the hard-regime summary."""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import RESULTS, selection_path  # noqa: E402

STYLE = {  # fixed categorical order; marker + dash as secondary encoding
    "ray": dict(color="#257de0", marker="o", ls="-", label="ray + tangent Sampson (ours)"),
    "pinhole": dict(color="#f47230", marker="s", ls="--", label="pinhole Sampson on distorted pixels"),
    "rectify": dict(color="#00b894", marker="^", ls=":", label="rectify to 120° view + Sampson"),
}
TXT, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#999999", "axes.labelcolor": TXT,
                     "xtick.color": TXT, "ytick.color": TXT, "axes.spines.top": False,
                     "axes.spines.right": False})

INJ = 5
fig, axes = plt.subplots(2, 2, figsize=(11, 6.6), constrained_layout=True,
                         gridspec_kw=dict(height_ratios=[1.25, 1]))
for col, ds, title in zip([0, 1], ["ue2", "rw"], ["UnrealEgo2", "UnrealEgo-RW"]):
    seq = json.load(open(selection_path(ds)))["selected"][0]
    z = np.load(f"{RESULTS}/curves_{ds}.npz")
    C, K, V = z["candidates"], list(z["keys"]), z["costs"]
    for row in [0, 1]:
        ax = axes[row, col]
        for m, st in STYLE.items():
            c = V[K.index(f"{seq}|16|session|{m}|median|{INJ}")]
            sel = slice(None) if row == 0 else (np.abs(C - INJ) <= 3)
            ax.plot(C[sel], c[sel], color=st["color"], ls=st["ls"], lw=2, marker=st["marker"], ms=5,
                    label=st["label"])
        ax.axvline(INJ, color="#777777", lw=1, zorder=0)
        ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
        ax.set_ylabel("median |residual| (px)")
        if row == 0:
            ax.set_ylim(bottom=0); ax.set_xlim(C[0] - 0.5, C[-1] + 0.5)
            name = seq.split("/")[-1] if ds == "ue2" else "/".join(seq.split("/")[2:])
            ax.set_title(f"{title}: {name}, injected offset = {INJ}", fontsize=10, color=TXT, loc="left")
        else:
            ax.set_yscale("log"); ax.set_xlabel("candidate offset (frames)")
            ax.set_title("zoom: true offset ± 3, log scale", fontsize=9, color=TXT, loc="left")
handles, labels = axes[0, 0].get_legend_handles_labels()
fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
fig.savefig(f"{RESULTS}/fig_cost_vs_offset.png", dpi=150)
print("wrote fig_cost_vs_offset.png")

# ---- hard-regime summary ----------------------------------------------------
d = pd.read_csv(f"{RESULTS}/hard.csv")
d["exact"] = d.error == 0
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), constrained_layout=True, sharey=True)
groups = [("all", 0.0, "all obs\nclean"), ("all", 2.0, "all obs\nσ = 2 px"),
          ("peripheral", 0.0, ">60° off-axis\nclean"), ("peripheral", 2.0, ">60° off-axis\nσ = 2 px")]
for ax, ds, title in zip(axes, ["ue2", "rw"], ["UnrealEgo2", "UnrealEgo-RW"]):
    x = np.arange(len(groups)); w = 0.26
    for k, (m, st) in enumerate(STYLE.items()):
        vals = [d[(d.dataset == ds) & (d.subset == s) & (d.sigma == sg) & (d.N == 10) &
                  (d.method == m)].exact.mean() for s, sg, _ in groups]
        bars = ax.bar(x + (k - 1) * w, vals, w - 0.03, color=st["color"], label=st["label"],
                      hatch={"ray": None, "pinhole": "//", "rectify": ".."}[m], edgecolor="white", lw=0)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.015, f"{100 * v:.0f}", ha="center",
                    fontsize=8, color=TXT)
    ax.set_xticks(x, [g[2] for g in groups], fontsize=9)
    ax.set_title(f"{title}: 10-frame snippet vs whole stream", fontsize=10, color=TXT, loc="left")
    ax.set_ylim(0, 1.08); ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True)
axes[0].set_ylabel("exact recovery rate")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
fig.savefig(f"{RESULTS}/fig_hard_regimes.png", dpi=150)
print("wrote fig_hard_regimes.png")

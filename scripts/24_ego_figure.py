"""Round 5 figure: exact offset recovery on the 12 head-mounted RW sequences, by regime, for
projected GT joints, the off-the-shelf detector (RTMW, real, sync-free) and the egocentric
heatmap network with a shuffled partner (sync-free). Error bars: 95 % sequence-level bootstrap.
Round 6 adds a fourth panel (drawn last, so the first three are unchanged): the same RTMW detector
with its hand keypoints kept (results/round6/ego_offsets_rtmw_hands.csv, see ROUND6.md).
Output: results/fig_ego_rw.png
"""
import os

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

R = os.path.join(os.path.dirname(__file__), "..", "results")
ST = {"ray": dict(color="#257de0", label="ray + tangent Sampson (ours)", hatch=None),
      "pinhole": dict(color="#f47230", label="pinhole Sampson on distorted pixels", hatch="//"),
      "rectify": dict(color="#00b894", label="rectify to 120° view + Sampson", hatch="..")}
TXT, GRID = "#333333", "#e5e5e5"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": "#999999", "axes.labelcolor": TXT, "xtick.color": TXT,
                     "ytick.color": TXT, "axes.spines.top": False, "axes.spines.right": False})
d = pd.read_csv(f"{R}/stretch/ego_offsets.csv")
d = pd.concat([d, pd.read_csv(f"{R}/round6/ego_offsets_rtmw_hands.csv")], ignore_index=True)
d["exact"] = (d.error == 0) * 100.0
REG = [("full", "all", "full clip\nall joints"), ("full", ">=60", "full clip\njoints ≥ 60°"),
       ("snippet10", ">=45", "10 frames\njoints ≥ 45°"), ("snippet10", ">=60", "10 frames\njoints ≥ 60°")]
SRC = [("gt", "projected GT joints (ideal)"), ("rtmw", "RTMW detector, real video (sync-free)"),
       ("ego_rw_ft_shuffle", "egocentric heatmap net, shuffled partner (sync-free)"),
       ("rtmw_hands", "RTMW + hand keypoints, real video (round 6)")]
rng = np.random.default_rng(0)
fig, axs = plt.subplots(1, 4, figsize=(17, 3.8), sharey=True, layout="constrained")
for ax, (src, title) in zip(axs, SRC):
    x = np.arange(len(REG)); w = 0.26
    for k, m in enumerate(ST):
        vals, lo, hi = [], [], []
        for reg, band, _ in REG:
            p = d[(d.source == src) & (d.regime == reg) & (d.band == band) & (d.method == m)].groupby("seq").exact.mean()
            bs = [p.iloc[rng.integers(0, len(p), len(p))].mean() for _ in range(1000)]
            vals.append(p.mean()); lo.append(p.mean() - np.percentile(bs, 2.5)); hi.append(np.percentile(bs, 97.5) - p.mean())
        ax.bar(x + (k - 1) * w, vals, w - 0.03, color=ST[m]["color"], hatch=ST[m]["hatch"], edgecolor="white", lw=0,
               label=ST[m]["label"], yerr=[lo, hi], error_kw=dict(ecolor="#555555", lw=1, capsize=2))
    ax.set_xticks(x, [r[2] for r in REG], fontsize=8.5)
    ax.set_title(title, fontsize=10, color=TXT, loc="left")
    ax.grid(axis="y", color=GRID, lw=0.8); ax.set_axisbelow(True); ax.set_ylim(0, 105)
axs[0].set_ylabel("exact offset recovered (%)")
handles, labels = axs[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False, fontsize=9)
fig.suptitle("Head-mounted fisheye rig, real video (UnrealEgo-RW, 12 sequences)", x=0.01, ha="left", fontsize=11, color=TXT)
fig.savefig(f"{R}/fig_ego_rw.png", dpi=150)
print("saved")

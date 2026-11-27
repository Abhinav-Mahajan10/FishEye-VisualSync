"""Tables + figure for the stress tests -> results/stress.md, results/fig_stress_*.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from common import RESULTS  # noqa: E402

STYLE = {"ray": dict(color="#257de0", marker="o", ls="-", label="ray + tangent Sampson (ours)"),
         "pinhole": dict(color="#f47230", marker="s", ls="--", label="pinhole Sampson on distorted pixels"),
         "rectify": dict(color="#00b894", marker="^", ls=":", label="rectify to 120° view + Sampson")}
TXT, GRID = "#333333", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#999999"})
out = ["# Stress tests: where the naive pinhole objective fails\n"]

# ---------------- S1 failure map ----------------
f = pd.read_csv(f"{RESULTS}/stress_failure_map.csv")
f["exact"] = f.error == 0          # NaN (no usable observation) counts as failure
f["has"] = f.estimate.notna()
Ns = ["2", "3", "5", "10", "20", "40", "full"]
f["N"] = f.N.astype(str)
bands = ["0-30", "30-45", "45-60", "60-70", "70-80", "0-180"]
for ds in ["ue2", "rw"]:
    out.append(f"\n## S1 failure map, {ds}: exact recovery (ray / pinhole / rectify), clean GT joints\n")
    out.append("Rows: off-axis band of the correspondences used (max of the two views). Columns: snippet "
               "length in frames ('full' = whole clip). Trials with no usable observation count as failures; "
               "the share of such trials is in brackets when > 0.\n")
    out.append("| band | " + " | ".join(Ns) + " |")
    out.append("|---|" + "---|" * len(Ns))
    for b in bands:
        cells = []
        for N in Ns:
            g = f[(f.dataset == ds) & (f.band == b) & (f.N == N)]
            if len(g) == 0:
                cells.append("–"); continue
            r = {m: 100 * gg.exact.mean() for m, gg in g.groupby("method")}
            miss = 100 * (1 - g[g.method == "ray"].has.mean())
            cells.append(f"{r['ray']:.0f} / {r['pinhole']:.0f} / {r['rectify']:.0f}" + (f" [{miss:.0f}]" if miss > 0.5 else ""))
        out.append(f"| {'all' if b == '0-180' else b + '°'} | " + " | ".join(cells) + " |")

fig, axes = plt.subplots(2, 5, figsize=(15, 6), constrained_layout=True, sharey=True)
for row, ds in enumerate(["ue2", "rw"]):
    for col, b in enumerate(bands[:5]):
        ax = axes[row, col]
        for m, st in STYLE.items():
            y = [f[(f.dataset == ds) & (f.band == b) & (f.N == N) & (f.method == m)].exact.mean() for N in Ns]
            ax.plot(range(len(Ns)), y, color=st["color"], ls=st["ls"], marker=st["marker"], lw=2, ms=5, label=st["label"])
        ax.set_xticks(range(len(Ns)), Ns, fontsize=8)
        ax.set_ylim(-0.03, 1.05); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
        ax.set_title(f"{'UnrealEgo2' if ds == 'ue2' else 'UnrealEgo-RW'}: {b}° off-axis", fontsize=9, loc="left", color=TXT)
        if row == 1:
            ax.set_xlabel("snippet length (frames)")
        if col == 0:
            ax.set_ylabel("exact recovery rate")
h, l = axes[0, 0].get_legend_handles_labels()
fig.legend(h, l, loc="outside lower center", ncol=3, frameon=False)
fig.savefig(f"{RESULTS}/fig_stress_failure_map.png", dpi=140)

# ---------------- S2 sub-frame ----------------
s = pd.read_csv(f"{RESULTS}/stress_subframe.csv")
out.append("\n## S2 sub-frame offsets (every k-th frame, right starts r frames later -> true offset r/k)\n")
out.append("Continuous search with linear interpolation of the right-view tracks. Error in (subsampled) frames.\n")
out.append("| dataset | k | method | mean \\|err\\| | median \\|err\\| | p90 \\|err\\| | within 0.1 frame | rounds to correct nearest frame |")
out.append("|---|---|---|---|---|---|---|---|")
s["round_ok"] = np.round(s.estimate) == np.round(s["true"] + 1e-9)
for (ds, k, m), g in s.groupby(["dataset", "k", "method"]):
    e = g.error
    out.append(f"| {ds} | {k} | {m} | {e.mean():.3f} | {e.median():.3f} | {e.quantile(0.9):.3f} | "
               f"{100 * (e <= 0.1).mean():.0f} % | {100 * g.round_ok.mean():.0f} % |")
fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), constrained_layout=True, sharey=True)
for ax, ds in zip(axes, ["ue2", "rw"]):
    g = s[s.dataset == ds]
    data_ = [g[g.method == m].error.values for m in STYLE]
    bp = ax.boxplot(data_, tick_labels=["ray", "pinhole", "rectify"], showfliers=True, patch_artist=True, widths=0.5)
    for patch, m in zip(bp["boxes"], STYLE):
        patch.set_facecolor(STYLE[m]["color"]); patch.set_alpha(0.75)
    ax.set_title(f"{'UnrealEgo2' if ds == 'ue2' else 'UnrealEgo-RW'}: sub-frame offset error", fontsize=10, loc="left")
    ax.set_ylabel("|estimate − truth| (frames)"); ax.grid(axis="y", color=GRID); ax.set_axisbelow(True)
fig.savefig(f"{RESULTS}/fig_stress_subframe.png", dpi=140)

# ---------------- S3 scarce ----------------
c = pd.read_csv(f"{RESULTS}/stress_scarce.csv")
c["exact"] = c.error == 0
out.append("\n## S3 scarce signal: a single joint type, short snippet (exact recovery)\n")
out.append("| dataset | joint | N | ray | pinhole | rectify |")
out.append("|---|---|---|---|---|---|")
for (ds, j, N), g in c.groupby(["dataset", "joint", "N"]):
    r = {m: 100 * gg.exact.mean() for m, gg in g.groupby("method")}
    out.append(f"| {ds} | {j} | {N} | {r['ray']:.0f} % | {r['pinhole']:.0f} % | {r['rectify']:.0f} % |")

out.append("\n" + open(f"{RESULTS}/stress_bias.md").read().split("\n", 1)[1])
txt = "\n".join(out)
open(f"{RESULTS}/stress.md", "w").write(txt)
print(txt)

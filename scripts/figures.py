"""Figures of the report (report/figures/*.pdf) and every number it quotes (results/numbers.md), from the CSVs."""
import os
import sys

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import unrealego as U  # noqa: E402
from fisheye_sync.geometry import essential, fundamental  # noqa: E402

OUT = f"{U.REPO}/report/figures"
R = U.RESULTS
METHODS = {"pinhole": ("pinhole on raw pixels", "#f47230", "s"),
           "rectify": ("rectify to 120°", "#00b894", "^"),
           "ray": ("rays + tangent Sampson (ours)", "#257de0", "o")}
BANDS = ["0-30", "30-45", "45-60", "60-70", "70-80"]
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix",
                     "font.size": 8, "axes.titlesize": 8, "legend.fontsize": 7.5, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.linewidth": 0.6, "xtick.major.width": 0.6,
                     "ytick.major.width": 0.6, "pdf.fonttype": 42, "savefig.bbox": "tight",
                     "savefig.pad_inches": 0.02})
GRID = dict(color="#e3e3e3", lw=0.6)


def read(name):
    d = pd.read_csv(f"{R}/{name}.csv", low_memory=False)
    d["exact"] = (d.error == 0) * 100.0                 # no estimate counts as a failure
    return d


def panels(specs, d, x, xs=None):
    """A row of panels of exact recovery per method against column x, one per (query, title, xlabel)."""
    fig, axs = plt.subplots(1, len(specs), figsize=(6.9, 1.45), sharey=True, gridspec_kw=dict(wspace=0.12))
    for ax, (query, title, xlabel) in zip(axs, specs):
        g = d.query(query)
        ticks = xs or sorted(g[x].unique())
        for m, (_, col, mk) in METHODS.items():
            y = g[g.method == m].groupby(x).exact.mean().reindex(ticks)
            ax.plot(range(len(ticks)), y, color=col, marker=mk, ms=3.5, lw=1.2)
        ax.set_xticks(range(len(ticks)), [f"{v:g}" if isinstance(v, float) else v.replace("-", "–") for v in ticks],
                      fontsize=6.5)
        ax.set_title(title, pad=3)
        ax.set_xlabel(xlabel)
        ax.grid(**GRID)
        ax.set_axisbelow(True)
        ax.set_ylim(-4, 104)
    axs[0].set_ylabel("exact recovery (%)")
    handles = [plt.Line2D([], [], color=c, marker=mk, ms=4, lw=1.2, label=lab) for lab, c, mk in METHODS.values()]
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3, frameon=False,
               handlelength=1.8, columnspacing=1.2)
    return fig


exact, real, sens, vggt = read("exact"), read("real"), read("sensitivity"), read("vggt_sync")
residuals = pd.read_csv(f"{R}/exact_residuals.csv")
os.makedirs(OUT, exist_ok=True)

# Teaser: epipolar curve of a fisheye pair against the pinhole line (needs the UnrealEgo-RW frames).
seq = "studio/2023_01_17/S1/seq_3-0-9"
cam_l, cam_r = U.cameras("rw")
if os.path.isdir(f"{U.DATA}/raw/rw_test_pose/{seq}"):
    E = essential(*U.rig_pose("rw", seq))
    F = fundamental(E, cam_l.K, cam_r.K)
    s = U.load("rw", seq)
    uv = s["uv_l"][:, 6]                                                    # left hand
    theta = cam_l.off_axis(uv)
    k = int(np.nanargmin(np.where((theta > 50) & (theta < 65) & (uv[:, 1] > cam_l.yc), np.abs(uv[:, 0] - cam_l.xc),
                                  np.nan)))
    u1, u2 = s["uv_l"][k, 6], s["uv_r"][k, 6]
    n = E @ cam_l.unproject(u1)                                             # epipolar plane normal, right camera frame
    e1 = np.cross(n, [0, 0, 1.0])
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(n, e1) / np.linalg.norm(n)
    phi = np.linspace(0, 2 * np.pi, 4000)[:, None]
    curve = cam_r.project(np.cos(phi) * e1 + np.sin(phi) * e2)
    curve = np.where(cam_r.in_image(curve)[:, None], curve, np.nan)
    a, b, c = F @ np.append(u1, 1)
    xs = np.array([0, cam_r.width])
    fig, axs = plt.subplots(1, 2, figsize=(3.3, 1.68), gridspec_kw=dict(wspace=0.03))
    for ax, side, cam, u in [(axs[0], "left", cam_l, u1), (axs[1], "right", cam_r, u2)]:
        img = np.asarray(Image.open(U.frame_paths(seq, side)[k]).convert("RGB"))
        yy, xx = np.mgrid[:img.shape[0], :img.shape[1]]
        ax.imshow(np.where((np.hypot(xx - cam.xc, yy - cam.yc) <= cam.radius)[..., None], img, 255))
        ax.add_patch(plt.Circle(u, 22, fill=False, color="white", lw=1.2))
        ax.set_xlim(0, cam.width)
        ax.set_ylim(cam.height, 0)
        ax.axis("off")
        ax.set_title(f"{side} camera", pad=2)
    axs[1].plot(curve[:, 0], curve[:, 1], color="white", lw=1.4)
    axs[1].plot(xs, -(a * xs + c) / b, color="black", lw=1.1, ls=(0, (3, 2)))
    axs[1].plot(xs, -(a * xs + c) / b, color="white", lw=1.1, ls=(3, (3, 2)))
    fig.savefig(f"{OUT}/teaser.pdf", dpi=400)

# Image radius of the lens vs the pinhole; pinhole bias vs one-frame signal by off-axis band (UnrealEgo2).
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(3.3, 1.45), gridspec_kw=dict(wspace=0.4, width_ratios=[1, 1.25]))
th = np.radians(np.linspace(0, 89.5, 300))
ax1.plot(np.degrees(th), cam_l.K[0, 0] * np.tan(th), color="#999999", lw=1.2, label=r"pinhole $f\tan\theta$")
ax1.plot(np.degrees(th), np.abs(cam_l.project(np.stack([np.sin(th), 0 * th, np.cos(th)], 1))[:, 0] - cam_l.xc),
         color="black", lw=1.2, label=r"fisheye $P(\theta)$")
ax1.axhline(cam_l.radius, color="#999999", lw=0.6, ls=":")
ax1.text(2, cam_l.radius + 25, "image edge", fontsize=6.5, color="#666666")
ax1.set(xlim=(0, 90), ylim=(0, 800), xticks=[0, 30, 60, 90], xlabel=r"off-axis angle $\theta$ (°)",
        ylabel="image radius (px)")
ax1.legend(frameon=False, loc="upper left", fontsize=6.5, handlelength=1.2)
ax1.set_title("(a)", loc="left", pad=2)
r = residuals[residuals.dataset == "ue2"].set_index(["method", "shift", "subset"])["median"].sort_index()
x = np.arange(len(BANDS))
ax2.bar(x - 0.2, r["pinhole", 0][BANDS], 0.38, color=METHODS["pinhole"][1], label="pinhole, correct offset")
ax2.bar(x + 0.2, r["ray", 1][BANDS], 0.38, color=METHODS["ray"][1], label="rays, one frame off")
ax2.set_xticks(x, [b.replace("-", "–\n") for b in BANDS], fontsize=6.5)
ax2.set(ylim=(0, 27), xlabel=r"off-axis band (°)", ylabel="median error (px)")
ax2.legend(frameon=False, loc="upper left", fontsize=6.5, handlelength=1, borderaxespad=0)
ax2.grid(axis="y", **GRID)
ax2.set_axisbelow(True)
ax2.set_title("(b)", loc="left", pad=2)
fig.savefig(f"{OUT}/bias.pdf")

# Exact recovery by off-axis band, exact correspondences.
panels([("dataset == 'ue2' and regime == 'snippet10'", "UnrealEgo2, 10 frames", "off-axis band (°)"),
        ("dataset == 'rw' and regime == 'snippet10'", "UnrealEgo-RW, 10 frames", "off-axis band (°)"),
        ("dataset == 'ue2' and regime == 'full'", "UnrealEgo2, full clips", "off-axis band (°)"),
        ("dataset == 'rw' and regime == 'full'", "UnrealEgo-RW, full clips", "off-axis band (°)")],
       exact, "subset", BANDS).savefig(f"{OUT}/failure_map.pdf")

# Per-sequence recovery with RTMW detections on peripheral joints (UnrealEgo-RW).
p = real.query("dataset == 'rw' and source == 'rtmw3' and regime == 'snippet10' and subset == '>=60'").pivot_table(
    index="unit", columns="method", values="exact").sort_values("ray", ascending=False)
fig, ax = plt.subplots(figsize=(3.3, 1.45))
x = np.arange(len(p))
ax.vlines(x, p.min(axis=1), p.max(axis=1), color="#cccccc", lw=0.8)
for m, (lab, col, mk) in METHODS.items():
    ax.plot(x, p[m], ls="none", marker=mk, ms=4, color=col, label=lab)
ax.set_xticks(x, [f"{i + 1}" for i in x], fontsize=6.5)
ax.set(xlabel="sequence (sorted by the ray-based error)", ylabel="exact recovery (%)", xlim=(-0.6, len(p) - 0.4))
ax.grid(axis="y", **GRID)
ax.set_axisbelow(True)
ax.legend(frameon=False, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=6.5, handletextpad=0.2,
          columnspacing=0.8)
fig.savefig(f"{OUT}/rw_sequences.pdf")

# Sensitivity to rotation error and pixel noise (10-frame snippets).
specs = [(f"regime == 'snippet10' and dataset == '{ds}' and subset == '{sub}' and sweep == '{sweep}'", title, xlabel)
         for sweep, xlabel in [("rot", "rotation error (°)"), ("noise", "pixel noise σ (px)")]
         for ds, sub, title in [("rw", ">=60", "UnrealEgo-RW, joints ≥ 60°"), ("h4d", "all", "Harmony4D, all joints")]]
panels(specs, sens, "level").savefig(f"{OUT}/sensitivity.pdf")


# results/numbers.md
def md(table, fmt="{:.0f}"):
    keys = table.index.nlevels
    table = table.reset_index()
    lines = ["| " + " | ".join(map(str, table.columns)) + " |", "|" + "---|" * len(table.columns)]
    for row in table.itertuples(index=False):
        cells = [("{:g}" if i < keys else fmt).format(v) if isinstance(v, float) else str(v) for i, v in enumerate(row)]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


def rates(d, index):
    """Exact recovery (%) and mean |error| (frames) per method; trials counted per method."""
    g = d.groupby(index + ["method"])
    t = pd.DataFrame(dict(exact=g.exact.mean(), err=g.error.mean(), trials=g.size())).unstack("method")
    cells = {m: t.exact[m].map("{:.1f}".format) + " (" + t.err[m].map("{:.2f}".format) + ")" for m in METHODS}
    return pd.DataFrame(dict(cells, trials=t.trials["ray"]))


def paired(d, other):
    """Ray minus other per unit (exact-recovery points): mean, 95 % bootstrap over units, wins / losses."""
    p = d.pivot_table(index="unit", columns="method", values="exact")
    diff = (p.ray - p[other]).to_numpy()
    boot = np.random.default_rng(0).choice(diff, (10000, len(diff))).mean(1)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    return f"{diff.mean():+.1f} [{lo:+.1f}, {hi:+.1f}], {(diff > 0).sum()} / {(diff < 0).sum()}"


out = ["# Numbers quoted in the report\n",
       "Exact recovery in %, mean |error| in frames in parentheses; no estimate counts as a failure.\n",
       "## Table: full clips, exact correspondences\n"]
full = exact.query("regime == 'full' and subset == 'all'").assign(margin=lambda d: d.cost_wrong / d.cost_true)
g = full.groupby(["dataset", "method"])
out.append(md(pd.DataFrame({"trials": g.size(), "exact": g.exact.mean(), "margin median": g.margin.median(),
                            "margin worst": g.margin.min()}), "{:.3g}"))
out.append("Median |error| at the true pairing (px), all frames:\n")
zero = residuals.query("subset == 'all' and shift == 0")
out.append(md(zero.pivot_table(index="dataset", columns="method", values="median"), "{:.3g}"))
out.append("Harmony4D by bin of the angle between the optical axes (135-180: facing pairs):\n")
h4d = exact[exact.dataset == "h4d"]
out.append(md(rates(pd.concat([h4d, h4d.assign(bin="all")]), ["regime", "bin"])))

out.append("## Figure: pinhole bias vs one-frame signal (median |error|, px)\n")
b = residuals[residuals.subset.isin(BANDS)]
b = b.pivot_table(index=["dataset", "subset"], columns=["method", "shift"], values="median")
out.append(md(pd.DataFrame({"pinhole at truth": b["pinhole", 0], "ray at truth": b["ray", 0],
                            "ray one frame off": b["ray", 1], "pinhole one frame off": b["pinhole", 1],
                            "signal / bias": b["ray", 1] / b["pinhole", 0]}), "{:.3g}"))

out.append("## Figure: failure map (exact correspondences)\n")
out.append(md(rates(exact[exact.dataset != "h4d"], ["dataset", "regime", "subset"])))

out.append("## Rectification to 120°: dropped correspondences (%)\n")
drops = pd.read_csv(f"{R}/exact_drops.csv")
drops = pd.concat([drops, drops.groupby("dataset", as_index=False).sum(numeric_only=True).assign(joint="all")])
drops["obs"], drops["pairs"] = 100 * (1 - drops.obs_kept / drops.obs), 100 * (1 - drops.pairs_kept / drops.pairs)
out.append(md(drops.set_index(["dataset", "joint"])[["obs", "pairs"]], "{:.1f}"))

out.append("## Table: real correspondences\n")
out.append(md(rates(real, ["dataset", "source", "regime", "subset"])))

out.append("## Figure: per-sequence comparison (UnrealEgo-RW; ray minus other, mean [95 % bootstrap], wins / losses)\n")
rows = []
for src in ("rtmw3", "rtmw2", "rtmw5", "gt"):
    for reg in ("snippet10", "full"):
        for sub in (">=60", ">=45", "all"):
            d = real.query(f"dataset == 'rw' and source == '{src}' and regime == '{reg}' and subset == '{sub}'")
            rows.append(dict(source=src, regime=reg, subset=sub,
                             **{f"vs {o}": paired(d, o) for o in ("pinhole", "rectify")}))
out.append(md(pd.DataFrame(rows).set_index("source")))

out.append("## 2D distance of detections and tracks from the projected GT joints (px)\n")
errors = pd.read_csv(f"{R}/keypoint_errors.csv")
out.append(md(errors.pivot_table(index=["dataset", "source"], columns="joint", values="median")))

out.append("## Stereo joint network vs GT joints by frame shift (UnrealEgo-RW)\n")
ego = pd.read_csv(f"{R}/egonet.csv")
out.append(md(ego[ego.unit == seq].set_index("shift").drop(columns="unit"), "{:.3g}"))
out.append("Median over the sequences:\n")
out.append(md(ego.groupby("shift").median(numeric_only=True), "{:.3g}"))

out.append("## Sensitivity: first level with exact recovery < 50 % (– if never)\n")
brk = []
for key, g in sens.groupby(["dataset", "sweep", "regime", "subset"]):
    e = g.groupby(["method", "level"]).exact.mean()
    brk.append(dict(zip(["dataset", "sweep", "regime", "subset"], key),
                    **{m: next((f"{lv:g}" for lv, x in e[m].items() if x < 50), "–") for m in METHODS}))
out.append(md(pd.DataFrame(brk).set_index("dataset")))
out.append(md(rates(sens, ["dataset", "sweep", "regime", "subset", "level"])))

out.append("## VGGT poses: error against the calibration (°, median / max)\n")
poses = pd.read_csv(f"{R}/vggt_poses.csv")
evaluated = poses.dataset.eq("rw") | (poses.unit + " " + poses.cam_a + "-" + poses.cam_b).isin(vggt.unit)
for name, p in [("all pairs", poses), ("evaluated units", poses[evaluated])]:
    g = p.groupby(["dataset", "input"])
    out.append(f"{name}:\n")
    out.append(md(pd.DataFrame({"rotation": g.rot_err_deg.median().map("{:.2f}".format) + " / "
                                + g.rot_err_deg.max().map("{:.2f}".format),
                                "translation direction": g.t_err_deg.median().map("{:.2f}".format) + " / "
                                + g.t_err_deg.max().map("{:.2f}".format)})))
out.append("## Offset recovery with VGGT poses\n")
out.append(md(rates(vggt, ["dataset", "regime", "subset", "pose"])))
open(f"{R}/numbers.md", "w").write("\n".join(out))
print(f"figures in {OUT}, numbers in {R}/numbers.md")

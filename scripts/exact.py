"""Experiments with exact correspondences: the datasets' 3D joints projected through the calibration.

Units: the selected UnrealEgo2 and UnrealEgo-RW sequences, and on Harmony4D up to 3 random camera pairs per
bin of the angle between their optical axes (pairs with >= 50 % of the joints co-visible) in every
subsequence, first 400 frames. Every unit runs the search protocol (full clips, 10- and 3-frame snippets), on
UnrealEgo for every off-axis subset. On UnrealEgo the script also measures each error at the true pairing and
one frame off, by off-axis band. It also counts the correspondences that rectification drops.
Output: results/exact.csv, exact_residuals.csv, exact_drops.csv
"""
import itertools
import os
import sys
from multiprocessing import Pool

os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from fisheye_sync import harmony4d as H, search as S, unrealego as U  # noqa: E402
from fisheye_sync.methods import make_methods  # noqa: E402

BANDS = ["all", "0-30", "30-45", "45-60", "60-70", "70-80"]


def units(ds, name):
    """(info, cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r, joint types) of the units of one task."""
    if ds != "h4d":
        s = U.load(ds, name)
        yield (dict(dataset=ds, unit=name, bin="", source="gt"), *U.cameras(ds), *U.rig_pose(ds, name),
               s["uv_l"], s["uv_r"], True, True, U.JOINT_TYPES)
        return
    rig = H.load_rig(name)
    X, C = H.load_joints(name)
    views = {c: H.view(rig, c, X[:400], C[:400]) for c in rig}
    covis = {c: rig[c][0].in_image(uv) & vis for c, (uv, vis) in views.items()}
    pairs = {b: [] for b in H.BINS}
    for a, b in itertools.combinations(sorted(rig), 2):
        if (covis[a] & covis[b]).mean() >= 0.5:
            pairs[H.axis_bin(H.relative_pose(rig, a, b)[0])].append((a, b))
    rng = S.rng(name)
    for bin_, cand in pairs.items():
        for k in rng.permutation(len(cand))[:3]:
            a, b = cand[k]
            (uv_a, vis_a), (uv_b, vis_b) = views[a], views[b]
            yield (dict(dataset="h4d", unit=f"{name} {a}-{b}", bin=bin_, source="gt"), rig[a][0], rig[b][0],
                   *H.relative_pose(rig, a, b), uv_a, uv_b, vis_a, vis_b, H.JOINT_TYPES)


def run(task):
    rows, errors, drops = [], [], []
    for info, cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r, types in units(*task):
        ms = make_methods(cam_l, cam_r, R, t, uv_l, uv_r, vis_l, vis_r)
        ang_l, ang_r = cam_l.off_axis(uv_l), cam_r.off_axis(uv_r)
        subsets = ["all"] if info["dataset"] == "h4d" else list(S.SUBSETS)
        rows += S.evaluate(ms, ang_l, ang_r, info, ["full", 10, 3], subsets)
        ray, _, rectify = ms
        for j, ty in enumerate(types):
            drops.append(dict(dataset=info["dataset"], joint=ty,
                              obs=ray.valid_l[:, j].sum() + ray.valid_r[:, j].sum(),
                              obs_kept=rectify.valid_l[:, j].sum() + rectify.valid_r[:, j].sum(),
                              pairs=(ray.valid_l[:, j] & ray.valid_r[:, j]).sum(),
                              pairs_kept=(rectify.valid_l[:, j] & rectify.valid_r[:, j]).sum()))
        if info["dataset"] == "h4d":
            continue
        i = np.arange(1, len(uv_l) - 1)
        for shift in (0, 1, -1):
            ang = np.maximum(ang_l[i], ang_r[i + shift])
            for m in ms:
                e = np.abs(m.residual(i, i + shift))
                ok = m.valid_l[i] & m.valid_r[i + shift] & np.isfinite(e)
                errors.append(pd.DataFrame(dict(dataset=info["dataset"], method=m.name, shift=abs(shift),
                                                error=e[ok], angle=ang[ok])))
    return rows, errors, drops


if __name__ == "__main__":
    tasks = [("h4d", s) for s in H.subsequences()] + [(ds, n) for ds in ("ue2", "rw") for n in U.selected(ds)]
    with Pool(16) as pool:
        out = pool.map(run, tasks, chunksize=1)
    pd.DataFrame([r for o in out for r in o[0]]).to_csv(f"{U.RESULTS}/exact.csv", index=False, float_format="%.6g")
    pd.DataFrame([r for o in out for r in o[2]]).groupby(["dataset", "joint"], sort=False).sum().to_csv(
        f"{U.RESULTS}/exact_drops.csv")
    e = pd.concat([x for o in out for x in o[1]])
    res = []
    for band in BANDS:
        lo, hi = S.SUBSETS[band]
        g = e[(e.angle >= lo) & (e.angle < hi)].groupby(["dataset", "method", "shift"]).error
        res.append(pd.DataFrame(dict(pairs=g.size(), median=g.median(), p99=g.quantile(0.99))).assign(subset=band))
    pd.concat(res).reset_index().to_csv(f"{U.RESULTS}/exact_residuals.csv", index=False, float_format="%.6g")

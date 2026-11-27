"""Integer time-offset search (written from scratch, no VisualSync code).

Offset convention: the right stream is the left stream delayed by `d` frames,
i.e. left local frame i shows the same instant as right local frame i - d.
For a candidate offset c we pair left i with right i - c over all frames where
both exist, and score the pairing with a robust mean of |residual| over all
(frame, joint) observations visible in both views. The estimate is the argmin.
"""
import numpy as np


def huber_mean(a, delta):
    a = np.abs(a)
    return np.mean(np.where(a <= delta, 0.5 * a ** 2, delta * (a - 0.5 * delta)))


def robust_cost(res, kind="median", huber_delta=2.0):
    if res.size == 0:
        return np.nan
    if kind == "median":
        return float(np.median(np.abs(res)))
    if kind == "huber":
        return float(huber_mean(res, huber_delta))
    raise ValueError(kind)


def make_clips(T, d, max_inject):
    """Original-frame index arrays of the two clips for an injected offset d.

    Both clips have the same length N = T - 2*max_inject (independent of d, so all
    injected offsets are scored on equally long clips). The left clip starts at
    frame max_inject, the right clip starts d frames later.
    """
    N = T - 2 * max_inject
    assert N > 0
    a0 = max_inject
    return np.arange(a0, a0 + N), np.arange(a0 + d, a0 + d + N)


def cost_curve(method, left_idx, right_idx, candidates, kind="median", huber_delta=2.0,
               joint_mask=None, min_overlap=10):
    """Cost for each candidate offset.

    left_idx / right_idx: original frame indices of the two clips (method.prepare was
    run on the full synchronised sequence, so features are indexed by original frame).
    """
    N_l, N_r = len(left_idx), len(right_idx)
    costs, counts = [], []
    for c in candidates:
        i = np.arange(N_l)
        k = i - c
        ok = (k >= 0) & (k < N_r)
        i, k = i[ok], k[ok]
        if len(i) < min_overlap:
            costs.append(np.nan); counts.append(0); continue
        gi, gk = left_idx[i], right_idx[k]
        vis = method.valid_l[gi] & method.valid_r[gk]
        if joint_mask is not None:
            vis = vis & joint_mask[None, :]
        res = method.residual(gi, gk)
        r = res[vis]
        r = r[np.isfinite(r)]
        costs.append(robust_cost(r, kind, huber_delta)); counts.append(r.size)
    return np.array(costs), np.array(counts)


def estimate_offset(costs, candidates):
    if np.all(~np.isfinite(costs)):
        return None
    return int(candidates[int(np.nanargmin(costs))])

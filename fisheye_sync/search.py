"""The offset-search protocol shared by every experiment.

Frames are indexed in the synchronised sequence. Injecting offset d makes the right video start d frames
after the left one; both clips are T - 2M frames long. A candidate c pairs left frame g with right frame
g + d - c, so c = d is correct. The cost of a candidate is the median |error| over the pairs that are
visible in both views and inside the subset; the estimate is the candidate with the lowest cost, and a
trial without any usable pair has no estimate (it counts as a failure).

full clip     the left clip against the right clip, at least 10 frame pairs per candidate
snippet N     N consecutive left-clip frames against the right video, at least max(2, N // 2) frame pairs,
              6 random starts per injected offset in SNIPPET_OFFSETS
subsets       correspondences whose larger off-axis angle of the two views (from the observed points)
              lies in the band
"""
import zlib

import numpy as np

M = 12
OFFSETS = [0, 1, -1, 2, -2, 3, -3, 5, -5, 8, -8, 12, -12]
SNIPPET_OFFSETS = [1, -1, 3, -3, 8, -8]
CANDIDATES = np.arange(-15, 16)
STARTS = 6
SUBSETS = {"all": (0, np.inf), "0-30": (0, 30), "30-45": (30, 45), "45-60": (45, 60), "60-70": (60, 70),
           "70-80": (70, 80), ">=45": (45, np.inf), ">=60": (60, np.inf)}


def rng(*key):
    """Generator seeded by a string key, the same in every process."""
    return np.random.default_rng(zlib.crc32(" ".join(map(str, key)).encode()))


def trials(unit, T, regimes, offsets=OFFSETS):
    """(regime, d, left frames, end of the right video, minimum pairs) for every trial on one unit.
    Snippet starts depend only on the unit and N, so every source and method sees the same snippets."""
    left = np.arange(M, T - M)
    for regime in regimes:
        if regime == "full":
            for d in offsets:
                yield "full", d, left, T - M + d, 10
            continue
        starts = rng(unit, regime).integers(0, len(left) - regime, size=(len(SNIPPET_OFFSETS), STARTS))
        for d, ss in zip(SNIPPET_OFFSETS, starts):
            if d in offsets:
                for s in ss:
                    yield f"snippet{regime}", d, left[s:s + regime], T, max(2, regime // 2)


def evaluate(methods, ang_l, ang_r, info, regimes, subsets=("all",), offsets=OFFSETS):
    """One row per trial, method and subset. info: the leading columns (dataset, unit, source, ...).
    ang_l / ang_r: (T, J) off-axis angles of the observed points."""
    bands = [SUBSETS[s] for s in subsets]
    rows = []
    for regime, d, left, end, min_pairs in trials(info["unit"], len(ang_l), regimes, offsets):
        for m in methods:
            costs = np.full((len(bands), len(CANDIDATES)), np.nan)
            for j, c in enumerate(CANDIDATES):
                right = left + d - c
                ok = (right >= M + d) & (right < end)
                if ok.sum() < min_pairs:
                    continue
                i, k = left[ok], right[ok]
                err = np.abs(m.residual(i, k))
                valid = m.valid_l[i] & m.valid_r[k] & np.isfinite(err)
                ang = np.maximum(ang_l[i], ang_r[k])
                for b, (lo, hi) in enumerate(bands):
                    e = err[valid & (ang >= lo) & (ang < hi)]
                    if e.size:
                        costs[b, j] = np.median(e)
            for s, cost in zip(subsets, costs):
                est = CANDIDATES[np.nanargmin(cost)] if np.isfinite(cost).any() else np.nan
                rows.append(dict(info, regime=regime, subset=s, method=m.name, injected=d, estimate=est,
                                 error=abs(est - d), cost_true=cost[CANDIDATES == d][0],
                                 cost_wrong=np.fmin.reduce(cost[CANDIDATES != d])))
    return rows

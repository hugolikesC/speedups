"""Exact cost difference for the fixed dense calibration expression."""

from operator import itemgetter


def solve(tables, expr):
    """Use the four catalogue roles and formula specified in the README."""
    if not all(tables):
        return 0

    runs, inputs, hidden, outputs = tables[:4]
    nr, nk, nh, np = len(runs), len(inputs), len(hidden), len(outputs)

    # Frame count and batch count belong to the same physical run.
    r = 0
    for frames, padding, batches, _ in runs:
        r += (frames + padding) * batches

    # Axis dimensions enter only linearly. No padded vectors are needed.
    active = itemgetter(0)
    pad = itemgetter(1)
    k = sum(map(active, inputs)) + sum(map(pad, inputs))
    h = sum(map(active, hidden)) + sum(map(pad, hidden))
    p = sum(map(active, outputs)) + sum(map(pad, outputs))

    # Each difference is summed over a pair of independent catalogues.
    width_gap = h * np - p * nh
    reuse_gap = r * nk - k * nr
    total = r * (2 * k - nk) * width_gap + p * (2 * h - nh) * reuse_gap
    for extra in tables[4:]:
        total *= len(extra)
    return total

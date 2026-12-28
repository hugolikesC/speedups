"""Minimum segment counts for prefixes of an editable chart trace."""

from bisect import bisect_right
from random import Random


def label():
    return ("Preview a chart polyline while changing zoom",
            "Sweep export tolerances for a jagged chart polyline")


def _shortcuts(heights):
    # A chord spans at most eight sampling intervals. Its weight is the
    # least integer vertical tolerance that accepts every intervening point.
    graph = []
    for i, base in enumerate(heights):
        row = []
        for j in range(i + 1, min(i + 9, len(heights))):
            span = j - i
            rise = heights[j] - base
            peak = 0
            for k in range(i + 1, j):
                delta = abs((heights[k] - base) * span - rise * (k - i))
                peak = max(peak, delta)
            row.append((j, (peak + span - 1) // span))
        graph.append(tuple(row))
    return tuple(graph)


def cases(seed):
    rng = Random(seed)

    def pick(n):
        return int(rng.random() * n)

    # Smooth changes in slope. Heights are in 1/64 of a reference pixel.
    curve = [0]
    slope = 0
    for _ in range(30 + pick(6)):
        slope = (3 * slope) // 4 + pick(57) - 28
        curve.append(curve[-1] + slope)

    # Half a screen pixel of error, converted to chart units during zoom.
    zoom = 70 + pick(90)
    preview = []
    for _ in range(9):
        target = 40 + pick(261)
        for tick in range(1, 9):
            percent = ((8 - tick) * zoom + tick * target + 4) // 8
            preview.append(3200 // percent)
        zoom = target

    # An export tool checks how much detail survives at each tolerance.
    jagged = tuple(pick(641) - 320 for _ in range(32 + pick(5)))
    steps = 66 + pick(13)
    cap = 64 * (4 + pick(4))
    sweep = tuple(i * cap // steps for i in range(steps + 1))
    return {"ordinary": ("hops", _shortcuts(curve), tuple(preview)),
            "adverse": ("hops", _shortcuts(jagged), sweep)}


def special(payload):
    """Index every improvement in attainable hop count using the graph alone."""
    kind, graph, requests = payload
    if kind != "hops":
        raise ValueError(kind)

    # At each depth, keep the smallest possible maximum edge weight.
    # An earlier path with no larger maximum dominates every continuation.
    best = [1 << 256] * len(graph)
    best[0] = 0
    wave = {0: 0}
    changes = {}
    depth = 0
    while wave:
        depth += 1
        improved = {}
        for u, prior in wave.items():
            for v, weight in graph[u]:
                cost = prior if prior >= weight else weight
                if cost < best[v]:
                    best[v] = cost
                    improved[v] = cost
        for v, cost in improved.items():
            changes.setdefault(cost, []).append((v, depth))
        wave = improved

    # Each vertex's recorded costs decrease strictly with depth. Processing
    # those costs in ascending order therefore installs shorter paths.
    cuts = sorted(changes)
    counts = [-1] * len(graph)
    counts[0] = 0
    answers = [tuple(counts)]
    for cut in cuts:
        for v, hops in changes[cut]:
            counts[v] = hops
        answers.append(tuple(counts))
    return tuple(answers[bisect_right(cuts, q)] for q in requests)

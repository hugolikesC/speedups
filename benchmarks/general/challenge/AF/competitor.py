"""Offline objective curves from route labels, job events and signal breaks."""

from bisect import bisect_left, bisect_right
from itertools import pairwise, repeat
from operator import itemgetter

_OPEN = 1 << 64


def _read(ceilings, values, queries):
    """Entry i covers queries above ceiling i-1 through ceiling i."""
    if len(values) == 1:
        return (values[0],) * len(queries)
    return tuple(map(values.__getitem__, map(bisect_left, repeat(ceilings), queries)))


def _route(graph, queries):
    # A suffix label is (total fee, negative bottleneck). Only retain
    # labels whose reach strictly improves as the fee increases.
    n = len(graph)
    low, high = min(queries), max(queries)
    ranks = sorted(set(queries)) if len(queries) < n else None
    labels = [None] * n
    labels[-1] = [(0, -high)]
    for i in range(n - 2, -1, -1):
        choices = []
        for j, capacity, fee in graph[i]:
            if capacity < low:
                continue
            if ranks is not None:
                capacity = ranks[bisect_right(ranks, capacity) - 1]
            limit = -capacity
            for cost, reach in labels[j]:
                if reach <= limit:
                    # The edge caps every remaining label at this capacity.
                    choices.append((cost + fee, limit))
                    break
                choices.append((cost + fee, reach))
        choices.sort()
        frontier = []
        previous = 1
        for label in choices:
            if label[1] < previous:
                frontier.append(label)
                previous = label[1]
        labels[i] = frontier
    ends = [-reach for _, reach in labels[0]]
    prices = [fee for fee, _ in labels[0]]
    if not ends or ends[-1] < high:
        prices.append(None)
    return _read(ends, prices, queries)


def _schedule(jobs, queries):
    if not jobs:
        return (0,) * len(queries)
    order = sorted(jobs, key=itemgetter(1))
    ends = [job[1] for job in order]
    starts = sorted((s, pay, i) for i, (s, _, pay) in enumerate(order))
    score = [0] * len(jobs)
    slack = [0] * len(jobs)
    keys = sorted(queries)
    bounds, values = [], []
    pos = 0
    while pos < len(keys):
        gap = keys[pos]
        cursor = best = prior = 0
        through = room = _OPEN
        last = -_OPEN
        for start, pay, i in starts:
            cut = start - gap
            # End times swept here belong to already processed starts.
            # The current job's own end is strictly above cut.
            while ends[cursor] <= cut:
                if score[cursor] > prior:
                    prior = score[cursor]
                    room = slack[cursor]
                    last = ends[cursor]
                cursor += 1
            score[i] = total = prior + pay
            separation = start - last
            slack[i] = reach = separation if separation < room else room
            if total > best or (total == best and reach > through):
                best, through = total, reach
        bounds.append(through)
        values.append(best)
        pos = bisect_right(keys, through, pos + 1)
    return _read(bounds, values, queries)


def _signal(samples, queries):
    n = len(samples)
    if n < 2:
        return (n,) * len(queries)

    # At the loosest tolerance, test whether all possible merges are
    # disjoint pairs. If so, each eligible edge saves exactly one segment.
    maximum = max(queries)
    cuts = []
    adjacent = False
    for x, y in pairwise(samples):
        width = abs(y - x)
        if width > maximum:
            adjacent = False
        elif adjacent:
            break
        else:
            adjacent = True
            cuts.append(width)
    else:
        cuts.sort()
        return tuple(n - bisect_right(cuts, q) for q in queries)

    keys = sorted(queries)
    bounds, values = [], []
    pos = len(keys)
    while pos:
        limit = keys[pos - 1]
        low = high = samples[0]
        count, widest = 1, 0
        for x in samples:
            if x < low:
                low = x
            elif x > high:
                high = x
            else:
                continue
            width = high - low
            if width > limit:
                count += 1
                low = high = x
            elif width > widest:
                widest = width
        bounds.append(limit)
        values.append(count)
        pos = bisect_left(keys, widest, 0, pos - 1)
    bounds.reverse()
    values.reverse()
    return _read(bounds, values, queries)


def competitor(payload):
    kind, data, queries = payload
    if not queries:
        return ()
    if kind == "route":
        return _route(data, queries)
    if kind == "schedule":
        return _schedule(data, queries)
    if kind == "signal":
        return _signal(data, queries)
    raise ValueError(kind)

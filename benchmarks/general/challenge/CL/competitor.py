"""Parameter batches with reusable local decisions and independent queue runs."""

from bisect import bisect_right
from itertools import accumulate


def _walk(data, limits, packing):
    """A cached edge leads to the next line start or the next retained point."""
    if packing:
        end = len(data)
        sums = tuple(accumulate(data, initial=0))
    else:
        end = len(data) - 1
    edges = [(0, 0)] * end
    ceiling = limits[-1] + 1
    table = {}
    change = 0
    for q in limits:
        if q >= change:
            change = ceiling
            path = [] if packing else [0]
            i = 0
            while i < end:
                j, until = edges[i]
                if q >= until:
                    if packing:
                        # A line must consume one box, even if it overflows.
                        base = sums[i]
                        j = bisect_right(sums, base + q, i + 2) - 1
                        until = sums[j + 1] - base if j < end else ceiling
                    else:
                        # Earlier candidates are now all inside the radius,
                        # including the previous destination if there was one.
                        j = j + 1 if j else i + 1
                        a, b = data[i]
                        while j < end:
                            x, y = data[j]
                            dx, dy = x - a, y - b
                            until = dx * dx + dy * dy
                            if until > q:
                                break
                            j += 1
                        else:
                            until = ceiling
                    edges[i] = j, until
                if until < change:
                    change = until
                path.append(j)
                i = j
            answer = tuple(path)
        table[q] = answer
    return table


def _queue(events, limits):
    maximum = limits[-1]
    ceiling = maximum + 1
    # A service this large empties every possible queue before the arrival.
    groups = [[]]
    for i, (served, added) in enumerate(events):
        if i and served >= maximum:
            groups.append([])
        groups[-1].append((i, served, added))

    cached = [(0, 0, ())] * len(groups)
    table = {}
    change = 0
    for q in limits:
        if q >= change:
            change = ceiling
            drops = []
            for g, group in enumerate(groups):
                until, load, rejected = cached[g]
                if q >= until:
                    load = 0
                    until = ceiling
                    rejected = []
                    for i, served, added in group:
                        load -= served
                        if load < 0:
                            load = 0
                        candidate = load + added
                        if candidate <= q:
                            load = candidate
                        else:
                            if candidate < until:
                                until = candidate
                            rejected.append(i)
                    cached[g] = until, load, rejected
                if until < change:
                    change = until
                drops.extend(rejected)
            answer = load, tuple(drops)
        table[q] = answer
    return table


def competitor(payload):
    kind, records, queries = payload
    if not queries:
        return ()
    if not records:
        return ((0, ()) if kind == "queue" else (),) * len(queries)
    limits = sorted(set(queries))
    if kind == "queue":
        table = _queue(records, limits)
    else:
        table = _walk(records, limits, kind == "layout")
    return tuple(map(table.__getitem__, queries))

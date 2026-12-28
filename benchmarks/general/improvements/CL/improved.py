"""Sweep integer limits, saving continuations only at new record lows."""

from bisect import bisect_right
from itertools import accumulate


def _route(data, limits, layout):
    ceiling = limits[-1] + 1
    if layout:
        end = len(data)
        prefix = list(accumulate(data, initial=0))
        # A bound beyond the last line that no limit can reach.
        prefix.append(prefix[-1] + ceiling)
        path = []
    else:
        end = len(data) - 1
        path = [0]

    links = [(0, 0)] * end
    # The initial continuation starts the first path with an empty history.
    history = [(ceiling, 0, len(path))]
    change = 0
    table = {}
    for q in limits:
        if q >= change:
            # The last popped entry is the earliest affected decision.
            while q >= change:
                change, i, mark = history.pop()
            del path[mark:]
            while i < end:
                j, expires = links[i]
                if q >= expires:
                    if layout:
                        base = prefix[i]
                        if j and prefix[j + 2] - base > q:
                            # The old line can fit exactly one more box.
                            j += 1
                        else:
                            # Force one box. On refresh at least two extra
                            # boxes are known to fit in this branch.
                            lo = j + 3 if j else i + 2
                            j = bisect_right(prefix, base + q, lo) - 1
                        expires = prefix[j + 1] - base
                    else:
                        j = j + 1 if j else i + 1
                        a, b = data[i]
                        while j < end:
                            x, y = data[j]
                            dx, dy = x - a, y - b
                            expires = dx * dx + dy * dy
                            if expires > q:
                                break
                            j += 1
                        else:
                            expires = ceiling
                    links[i] = j, expires
                if expires < change:
                    history.append((change, i, len(path)))
                    change = expires
                path.append(j)
                i = j
            answer = tuple(path)
        table[q] = answer
    return table


def _admission(events, limits):
    n = len(events)
    maximum = limits[-1]
    ceiling = maximum + 1
    # Each run owns its history and the indices it dropped. The first
    # replay discovers independent runs, without a separate boundary pass.
    runs = [(0, n, [(ceiling, 0, 0, 0)], [])]
    change = 0
    table = {}
    for q in limits:
        if q >= change:
            change = ceiling
            rejected = []
            active = []
            for run in runs:
                until, end, history, drops = run
                if q >= until:
                    while q >= until:
                        until, start, load, mark = history.pop()
                    del drops[mark:]
                    for i in range(start, end):
                        served, added = events[i]
                        load -= served
                        if load <= 0:
                            load = 0
                            if served >= maximum and drops and q < maximum:
                                # All capacities drain here. Retain the old
                                # run only if it has output to contribute.
                                active.append((until, i, history, drops))
                                if until < change:
                                    change = until
                                rejected.extend(drops)
                                until, history, drops = ceiling, [], []
                        candidate = load + added
                        if candidate <= q:
                            load = candidate
                        else:
                            if candidate < until:
                                # At the first newly accepted event, resume
                                # *after* accepting it, with its exact load.
                                history.append((until, i + 1, candidate, len(drops)))
                                until = candidate
                            drops.append(i)
                    if end == n:
                        final_load = load
                    if not drops:
                        continue
                    run = until, end, history, drops
                active.append(run)
                if until < change:
                    change = until
                rejected.extend(drops)
            runs = active
            answer = final_load, tuple(rejected)
        table[q] = answer
    return table


def improved(payload):
    """Return the complete tuple in request order, including duplicates."""
    kind, data, queries = payload
    if kind not in ("layout", "trail", "queue"):
        raise ValueError(kind)
    if not queries:
        return ()
    if not data:
        return ((0, ()) if kind == "queue" else (),) * len(queries)
    limits = sorted(set(queries))
    if kind == "queue":
        table = _admission(data, limits)
    else:
        table = _route(data, limits, kind == "layout")
    return tuple(map(table.__getitem__, queries))

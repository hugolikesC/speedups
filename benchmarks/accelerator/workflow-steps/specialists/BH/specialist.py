"""Exact tour forecasts for contiguous depot circuits and their feeder yards."""

from itertools import accumulate


def _index(nxt, cost):
    """Give every stage a circuit and an offset in both steps and seconds."""
    prefix = list(accumulate(cost, initial=0))
    routes = []
    base = 0
    n = len(nxt)
    while base < n:
        # The first edge back to the depot closes the contiguous circuit.
        end = nxt.index(base, base) + 1
        period = end - base
        lap = prefix[end] - prefix[base]
        routes.extend([(base, base, period, lap)] * period)
        if end < n and nxt[end] == base:
            # Inspection is one step before loading. Each yard is two steps
            # before loading. Their prefix entries will never be endpoints
            # of a walk of at least two steps.
            gate = end
            prefix[gate] = prefix[base] - cost[gate]
            routes.append((base, gate + 1, period, lap))
            end += 1
            while end < n and nxt[end] == gate:
                prefix[end] = prefix[gate] - cost[end]
                routes.append((base, end + 2, period, lap))
                end += 1
        base = end
    return routes, prefix


def solve(nxt, cost, queries):
    if not queries:
        return ()
    n = len(nxt)
    if n == 1:
        unit = cost[0]
        return tuple((0, k * unit) for _, k in queries)

    dense = 6 * len(queries) >= n
    routes = None
    base = end = 0
    answers = []
    for start, k in queries:
        if k < 3:
            if k == 0:
                answers.append((start, 0))
            elif k == 1:
                answers.append((nxt[start], cost[start]))
            else:
                mid = nxt[start]
                answers.append((nxt[mid], cost[start] + cost[mid]))
            continue

        if dense:
            if routes is None:
                routes, prefix = _index(nxt, cost)
            base, pivot, period, lap = routes[start]
            turns, phase = divmod(k + start - pivot, period)
            final = base + phase
            answers.append((final, turns * lap + prefix[final] - prefix[start]))
            continue

        # Sparse dispatch batches keep only the most recently used circuit.
        # Two literal transitions suffice to enter it from any starting stage.
        extra = 0
        if not base <= start < end:
            mid = nxt[start]
            if mid < start:
                extra = cost[start] + cost[mid]
                start = nxt[mid]
                k -= 2
            if not base <= start < end:
                last = start
                while nxt[last] > last:
                    last = nxt[last]
                base = nxt[last]
                end = last + 1
                period = end - base
                prefix = tuple(accumulate(cost[base:end], initial=0))
                lap = prefix[-1]
        offset = start - base
        turns, phase = divmod(k + offset, period)
        answers.append((base + phase, extra + turns * lap + prefix[phase] - prefix[offset]))
    return tuple(answers)

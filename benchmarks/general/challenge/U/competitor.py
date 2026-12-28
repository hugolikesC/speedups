"""Local, application-specific indexes for nonnegative integer limits."""

from bisect import bisect_right
from itertools import accumulate


def _layout(widths, limits):
    # Every line has a mandatory first item. Only longer lines constrain
    # the lower endpoint. The first excluded item constrains the upper one.
    n = len(widths)
    offsets = tuple(accumulate(widths, initial=0))
    starts, spans, results = [], [], []
    for limit in limits:
        index = bisect_right(starts, limit)
        if index:
            stop, answer = spans[index - 1]
            if limit < stop:
                results.append(answer)
                continue

        start, stop = 0, 1 << 256
        ends = []
        pos = 0
        while pos < n:
            origin = offsets[pos]
            end = bisect_right(offsets, origin + limit, pos + 2) - 1
            if end > pos + 1:
                need = offsets[end] - origin
                if need > start:
                    start = need
            if end < n:
                extra = offsets[end + 1] - origin
                if extra < stop:
                    stop = extra
            ends.append(end)
            pos = end
        answer = tuple(ends)
        results.append(answer)
        if len(starts) < 128:
            starts.insert(index, start)
            spans.insert(index, (stop, answer))
    return tuple(results)


def _priority(costs, budgets):
    # Partition by the first rejection. Each bucket has its own recent
    # subinterval, plus an immutable copy of its always-accepted prefix.
    n = len(costs)
    totals = tuple(accumulate(costs, initial=0))
    cheaper = [n] * n
    pending = []
    for j, cost in enumerate(costs):
        while pending and cost < costs[pending[-1]]:
            cheaper[pending.pop()] = j
        pending.append(j)
    buckets = [None] * (n + 1)
    results = []
    for budget in budgets:
        first = bisect_right(totals, budget) - 1
        entry = buckets[first]
        if entry is None:
            prefix = tuple(range(first))
        else:
            low, high, prefix, answer = entry
            if low <= budget < high:
                results.append(answer)
                continue
        spent = totals[first]
        if first == n:
            high = 1 << 256
            answer = prefix
        else:
            high = totals[first + 1]
            j = cheaper[first]
            tail = []
            while j < n:
                threshold = spent + costs[j]
                if threshold <= budget:
                    tail.append(j)
                    spent = threshold
                    j += 1
                else:
                    if threshold < high:
                        high = threshold
                    j = cheaper[j]
            answer = prefix + tuple(tail)
        buckets[first] = spent, high, prefix, answer
        results.append(answer)
    return tuple(results)


def _search(graph, limits):
    # A linear-space alternative for graphs where all snapshots may be costly.
    results = []
    low = high = 0
    for limit in limits:
        if not low <= limit < high:
            low, high = 0, 1 << 256
            depths = [-1] * len(graph)
            depths[0] = 0
            frontier = [0]
            depth = 0
            while frontier:
                depth += 1
                following = []
                for u in frontier:
                    for v, delay in graph[u]:
                        if depths[v] != -1:
                            continue
                        if delay <= limit:
                            depths[v] = depth
                            following.append(v)
                            if delay > low:
                                low = delay
                        elif delay < high:
                            high = delay
                frontier = following
            answer = tuple(depths)
        results.append(answer)
    return tuple(results)


def _transit(graph, limits):
    # For each vertex, find every strict improvement in the smallest
    # achievable maximum delay as the allowed hop count increases.
    n = len(graph)
    if n > 64:
        return _search(graph, limits)
    best = [1 << 256] * n
    best[0] = 0
    layer = {0: 0}
    changes = {}
    for hops in range(1, n):
        better = {}
        for u, prior in layer.items():
            for v, delay in graph[u]:
                bottleneck = delay if delay > prior else prior
                if bottleneck < best[v]:
                    better[v] = best[v] = bottleneck
        if not better:
            break
        for v, threshold in better.items():
            changes.setdefault(threshold, []).append((v, hops))
        layer = better

    # Ascending thresholds enable longer paths first, then shorter paths.
    # All simultaneous improvements belong to one distance vector.
    cuts = sorted(changes)
    distances = [-1] * n
    distances[0] = 0
    snapshots = [tuple(distances)]
    for cut in cuts:
        for v, hops in changes[cut]:
            distances[v] = hops
        snapshots.append(tuple(distances))
    return tuple(snapshots[bisect_right(cuts, q)] for q in limits)


def competitor(payload):
    """Answer each request in order with fresh indexes for the fixed input."""
    kind, data, limits = payload
    if kind == "wrap":
        return _layout(data, limits)
    if kind == "jobs":
        return _priority(data, limits)
    if kind == "hops":
        return _transit(data, limits)
    raise ValueError(kind)

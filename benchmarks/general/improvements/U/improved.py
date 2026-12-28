"""Batch scalar decisions on the requested limits and restore input order."""

from bisect import bisect_left, bisect_right
from itertools import accumulate


def _rows(widths, answers):
    """Keep every old row before the first one that must split."""
    n = len(widths)
    offsets = tuple(accumulate(widths, initial=0))
    if type(offsets[-1]) is not int:
        # Preserve left-to-right arithmetic if a caller uses fractional units.
        for limit in answers:
            answers[limit] = _single("wrap", widths, limit)
        return
    # Start at the unconstrained solution. A mandatory item needs no width.
    ends = [n]
    floor = offsets[-1] if n > 1 else 0
    floors = [floor]
    reply = (n,)
    for limit in sorted(answers, reverse=True):
        if limit < floor:
            keep = bisect_right(floors, limit)
            del ends[keep:]
            del floors[keep:]
            pos = ends[-1] if keep else 0
            floor = floors[-1] if keep else 0
            while pos < n:
                origin = offsets[pos]
                end = bisect_right(offsets, origin + limit, pos + 2) - 1
                if end > pos + 1:
                    need = offsets[end] - origin
                    if need > floor:
                        floor = need
                ends.append(end)
                floors.append(floor)
                pos = end
            reply = tuple(ends)
        answers[limit] = reply


def _jobs(costs, answers):
    """Only reconsider jobs after the first lost admission."""
    n = len(costs)
    totals = list(accumulate(costs))
    if type(totals[-1]) is not int:
        for limit in answers:
            answers[limit] = _single("jobs", costs, limit)
        return
    levels = sorted(answers, reverse=True)
    fixed = bisect_right(totals, levels[-1])
    if fixed == n:
        reply = tuple(range(n))
        for limit in answers:
            answers[limit] = reply
        return

    # A rejected job can skip to a strictly cheaper one. A suffix minimum
    # also lets us stop at once when even the cheapest option is too dear.
    cheaper = [n] * n
    least = costs[-1]
    minima = [least] * n
    for i in range(n - 2, fixed - 1, -1):
        price = costs[i]
        if price <= least:
            least = price
        else:
            j = i + 1
            while costs[j] >= price:
                j = cheaper[j]
            cheaper[i] = j
        minima[i] = least

    # Initially every job is admitted. The first limit can invalidate the
    # entire plan. The entries before fixed never need any repair.
    chosen = list(range(n))
    spent = totals[-1]
    reply = tuple(chosen) if levels[0] >= spent else ()
    for limit in levels:
        if limit < spent:
            keep = bisect_right(totals, limit, fixed)
            lost = chosen[keep]
            del chosen[keep:]
            del totals[keep:]
            spent = totals[-1] if keep else 0
            i = cheaper[lost]
            while i < n and minima[i] <= limit - spent:
                total = spent + costs[i]
                if total <= limit:
                    chosen.append(i)
                    totals.append(total)
                    spent = total
                    i += 1
                else:
                    i = cheaper[i]
            reply = tuple(chosen)
        answers[limit] = reply


def _hops(graph, answers):
    """Propagate only path improvements that serve a new requested limit."""
    levels = sorted(answers)
    low = levels[0]
    n = len(graph)
    distance = [-1] * n
    distance[0] = 0
    events = [None] * len(levels)
    # Between rounds, cap[v] is the largest unserved limit, or -1 if
    # there is none. Inside a round it tracks the best proposal.
    cap = [levels[-1]] * n
    cap[0] = -1
    layer = {0: low}
    for depth in range(1, n):
        better = {}
        for u, prior in layer.items():
            for v, delay in graph[u]:
                bound = cap[v]
                if prior <= bound and delay <= bound:
                    better[v] = cap[v] = delay if delay > prior else prior
        if not better:
            break
        for v, threshold in better.items():
            if threshold == low:
                distance[v] = depth
                cap[v] = -1
            else:
                rank = bisect_left(levels, threshold)
                cap[v] = levels[rank - 1]
                bucket = events[rank]
                if bucket is None:
                    events[rank] = bucket = []
                bucket.append((v, depth))
        layer = better

    reply = tuple(distance)
    for limit, changes in zip(levels, events):
        if changes:
            for v, depth in changes:
                distance[v] = depth
            reply = tuple(distance)
        answers[limit] = reply


def _single(kind, data, limit):
    """One distinct limit needs no cross-request index."""
    if kind == "hops":
        dist = [-1] * len(data)
        dist[0] = 0
        queue = [0]
        for u in queue:
            depth = dist[u] + 1
            for v, delay in data[u]:
                if dist[v] < 0 and delay <= limit:
                    dist[v] = depth
                    queue.append(v)
        return tuple(dist)

    output = []
    used = 0
    if kind == "wrap":
        for i, width in enumerate(data):
            if used and used + width > limit:
                output.append(i)
                used = 0
            used += width
        output.append(len(data))
    else:
        for i, cost in enumerate(data):
            if used + cost <= limit:
                used += cost
                output.append(i)
    return tuple(output)


def improved(payload):
    """Return one immutable answer for every request in original order."""
    kind, data, requests = payload
    if kind not in ("wrap", "jobs", "hops"):
        raise ValueError(kind)
    if not requests:
        return ()
    if not data:
        return ((),) * len(requests)
    answers = dict.fromkeys(requests)
    if len(answers) == 1:
        return (_single(kind, data, requests[0]),) * len(requests)
    if kind == "wrap":
        _rows(data, answers)
    elif kind == "jobs":
        _jobs(data, answers)
    else:
        _hops(data, answers)
    return tuple(map(answers.__getitem__, requests))

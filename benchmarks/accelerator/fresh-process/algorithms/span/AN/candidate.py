"""Offline range statistics with two disjoint-set forests over whole blocks."""

from math import isqrt


def _direct(values, left, right):
    if left == right:
        return None, None, 0
    if right == left + 1:
        x = values[left]
        return x, x, x
    part = values[left:right]
    return min(part), max(part), sum(part)


def _root(parent, i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


def _sweep(values, windows, origin, span, answers):
    # Balance Python work on span / width blocks against the two short edges.
    width = max(1, isqrt(16 * span // len(windows)))
    count = span // width
    ending = [None] * count
    cutoff = 2 * width
    for key in windows:
        left, right = key
        if right - left < cutoff:
            answers[key] = _direct(values, left, right)
            continue
        # At least one complete block now fits, even for an unaligned start.
        end = (right - origin) // width - 1
        if ending[end] is None:
            ending[end] = []
        ending[end].append(key)

    low_parent = list(range(count))
    high_parent = low_parent.copy()
    lows = [0] * count
    highs = [0] * count
    before = [0] * count
    running = 0
    rising, falling = [], []
    pos = origin
    for i, batch in enumerate(ending):
        stop = pos + width
        lo, hi, total = _direct(values, pos, stop)
        pos = stop
        before[i] = running
        running += total
        lows[i], highs[i] = lo, hi
        while rising and lows[rising[-1]] > lo:
            low_parent[rising.pop()] = i
        rising.append(i)
        while falling and highs[falling[-1]] < hi:
            high_parent[falling.pop()] = i
        falling.append(i)

        if batch is None:
            continue
        p, q = rising[0], falling[0]
        for key in batch:
            left, right = key
            a = (left - origin + width - 1) // width
            # If the global extreme lies in the interval it wins immediately.
            low = lows[p if a <= p else _root(low_parent, a)]
            high = highs[q if a <= q else _root(high_parent, a)]
            subtotal = running - before[a]
            if width > 1:
                edges = values[left:origin + a * width] + values[stop:right]
                if edges:
                    subtotal = sum(edges, subtotal)
                    candidates = edges + (low, high)
                    low, high = min(candidates), max(candidates)
            answers[key] = low, high, subtotal
        ending[i] = None


def solve(values, requests):
    if not requests:
        return ()
    if not values:
        return ((None, None, 0),) * len(requests)
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        return (_direct(values, *requests[0]),) * len(requests)

    answers = dict.fromkeys(requests)
    windows = []
    first, last, work = len(values), 0, 0
    for key in answers:
        left, right = key
        size = right - left
        if size <= 32:
            answers[key] = _direct(values, left, right)
        else:
            windows.append(key)
            if left < first:
                first = left
            if right > last:
                last = right
            work += size

    if windows:
        span = last - first
        if work <= 2 * span:
            for key in windows:
                answers[key] = _direct(values, *key)
        else:
            _sweep(values, windows, first, span, answers)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

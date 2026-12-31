"""Offline positional sweep with one Fenwick tree for counts and weights."""

from bisect import bisect_left, bisect_right
from functools import partial
from operator import itemgetter


def _scan(rows, request):
    l, r, low, high = request
    if high <= low:
        return 0, 0
    count = total = 0
    for key, weight in rows[l:r]:
        if low <= key < high:
            count += 1
            total += weight
    return count, total


def _axis(rows, start, stop, jobs):
    # Number bins from 1. Each bound maps to the prefix ending below it.
    distinct = set(map(itemgetter(0), rows[start:stop]))
    cuts = {v for _, _, lo, hi in jobs for v in (lo, hi)}
    if len(distinct) < len(cuts):
        keys = sorted(distinct)
        rank = dict(zip(keys, range(1, len(keys) + 1)))
        return len(keys), rank.__getitem__, partial(bisect_left, keys)

    # Inside one gap between successive bounds, all keys are interchangeable.
    bounds = sorted(cuts)
    rank = dict(zip(bounds, range(len(bounds))))
    locate = partial(bisect_right, bounds)
    if 2 * len(distinct) <= stop - start:
        locate = {key: locate(key) for key in distinct}.__getitem__
    return len(bounds) - 1, locate, rank.__getitem__


def _sweep(rows, jobs, start, stop, answers):
    size, locate, cut = _axis(rows, start, stop, jobs)
    # The low bits hold a count even when the packed integer is negative.
    shift = (stop - start).bit_length()
    mask = (1 << shift) - 1
    if size == 1:
        # A one-cell tree needs only the running value at each position.
        prefix = [0]
        value = 0
        for key, weight in rows[start:stop]:
            if locate(key) == 1:
                value += (weight << shift) + 1
            prefix.append(value)
        for request in jobs:
            l, r, low, high = request
            value = 0 if cut(low) == cut(high) else prefix[r - start] - prefix[l - start]
            answers[request] = (value & mask, value >> shift)
        return

    # The position is already an array index. Link events at equal positions.
    heads = [None] * (stop - start + 1)
    active = 0
    for request in jobs:
        l, r, low, high = request
        a, b = cut(low), cut(high)
        if a == b:
            answers[request] = (0, 0)
            continue
        if l == start:
            answers[request] = 0
            active += 1
        else:
            heads[l - start] = (a, b, request, heads[l - start])
        heads[r - start] = (a, b, request, heads[r - start])

    tree = [0] * (size + 1)
    up = [i + (i & -i) for i in range(size + 1)]
    down = [i & (i - 1) for i in range(size + 1)]
    previous = start
    for offset, event in enumerate(heads):
        if event is None:
            continue
        heads[offset] = None
        position = start + offset
        if active:
            if size >= 16 and position - previous >= size:
                # No intervening query needs these updates separately.
                delta = [0] * (size + 1)
                for key, weight in rows[previous:position]:
                    i = locate(key)
                    if 0 < i <= size:
                        delta[i] += (weight << shift) + 1
                for i in range(1, size + 1):
                    tree[i] += delta[i]
                    parent = up[i]
                    if parent <= size:
                        delta[parent] += delta[i]
            else:
                for key, weight in rows[previous:position]:
                    i = locate(key)
                    if 0 < i <= size:
                        value = (weight << shift) + 1
                        while i <= size:
                            tree[i] += value
                            i = up[i]
        previous = position

        while event is not None:
            a, b, request, event = event
            # Cancel the common tail of the two Fenwick prefix traversals.
            value = 0
            while b > a:
                value += tree[b]
                b = down[b]
            while a > b:
                value -= tree[a]
                a = down[a]
            if position == request[0]:
                answers[request] = value
                active += 1
            else:
                value -= answers[request]
                answers[request] = (value & mask, value >> shift)
                active -= 1


def solve(rows, requests):
    if not rows or not requests:
        return ((0, 0),) * len(requests)
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        return (_scan(rows, first),) * len(requests)
    answers = dict.fromkeys(requests)
    jobs = []
    width = stop = 0
    start = len(rows)
    for request in answers:
        l, r, low, high = request
        if l == r or high <= low:
            answers[request] = (0, 0)
        elif r - l <= 48:
            answers[request] = _scan(rows, request)
        else:
            jobs.append(request)
            width += r - l
            start = min(start, l)
            stop = max(stop, r)

    if jobs:
        if width <= 8 * (stop - start) + 48 * len(jobs):
            for request in jobs:
                answers[request] = _scan(rows, request)
        else:
            _sweep(rows, jobs, start, stop, answers)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

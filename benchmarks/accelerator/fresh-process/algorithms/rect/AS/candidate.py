"""Exact weighted rectangle queries over an ordered sequence."""

from bisect import bisect_left
from itertools import accumulate
from operator import itemgetter


def _pack(block):
    key = itemgetter(0)
    block.sort(key=key)
    keys = tuple(map(key, block))
    prefix = tuple(accumulate(map(itemgetter(1), block), initial=0))
    return keys[0], keys[-1], keys, prefix


def _levels(rows, start, stop, jobs, volume):
    # Count only aligned whole-block visits and stop counting once there
    # are enough to justify the new level. Partial ends buy no reuse here.
    span = stop - start
    sizes = []
    for size in (64, 512, 4096):
        if size > span or size * span > 16 * volume:
            break
        needed = (span + 15) // 16
        for left, right, _, _ in jobs:
            a = (left - start + size - 1) // size
            b = (right - start) // size
            if b > a:
                needed -= b - a
                if needed <= 0:
                    break
        if needed > 0:
            break
        sizes.append(size)
    if not sizes:
        return []
    # Every larger block combines eight sorted runs in the private copy.
    work = list(rows[start:stop])
    levels = []
    for size in sizes:
        level = []
        for i in range(0, len(work) - size + 1, size):
            block = work[i:i + size]
            level.append(_pack(block))
            if size != sizes[-1]:
                work[i:i + size] = block
        levels.append(level)
    return levels


def _cover(levels, a, b):
    # [a, b) is in units of the current level. Peel incomplete groups.
    if len(levels) == 1:
        return levels[0][a:b]
    blocks = []
    for level in levels[:-1]:
        start, stop = (a + 7) // 8, b // 8
        if start >= stop:
            return blocks + level[a:b]
        blocks.extend(level[a:8 * start])
        blocks.extend(level[8 * stop:b])
        a, b = start, stop
    blocks.extend(levels[-1][a:b])
    return blocks


def _scan(rows, lo, hi):
    count = total = 0
    for key, weight in rows:
        if lo <= key < hi:
            count += 1
            total += weight
    return count, total


def _query(rows, origin, levels, request):
    left, right, lo, hi = request
    a, b = (left - origin + 63) // 64, (right - origin) // 64
    if a >= b or not levels:
        return _scan(rows[left:right], lo, hi)
    edges = rows[left:origin + a * 64] + rows[origin + b * 64:right]
    count, total = _scan(edges, lo, hi)
    for low, high, keys, prefix in _cover(levels, a, b):
        if high < lo or hi <= low:
            continue
        i = 0 if lo <= low else bisect_left(keys, lo)
        j = len(keys) if high < hi else bisect_left(keys, hi, i)
        count += j - i
        total += prefix[j] - prefix[i]
    return count, total


def _shared_band(rows, start, stop, jobs, answers):
    lo, hi = jobs[0][2:]
    counts, sums = [0], [0]
    count = total = 0
    for key, weight in rows[start:stop]:
        if lo <= key < hi:
            count += 1
            total += weight
        counts.append(count)
        sums.append(total)
    for request in jobs:
        i, j = request[0] - start, request[1] - start
        answers[request] = counts[j] - counts[i], sums[j] - sums[i]


def solve(rows, requests):
    if not rows or not requests:
        return ((0, 0),) * len(requests)
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        left, right, lo, hi = first
        answer = _scan(rows[left:right], lo, hi) if lo < hi else (0, 0)
        return (answer,) * len(requests)

    answers = dict.fromkeys(requests, (0, 0))
    jobs = [q for q in answers if q[0] < q[1] and q[2] < q[3]]
    if not jobs:
        return ((0, 0),) * len(requests)
    start = min(map(itemgetter(0), jobs))
    stop = max(map(itemgetter(1), jobs))
    length = stop - start
    volume = sum(q[1] - q[0] for q in jobs)
    if volume <= 6 * length:
        for request in jobs:
            left, right, lo, hi = request
            answers[request] = _scan(rows[left:right], lo, hi)
    elif all(q[2:] == jobs[0][2:] for q in jobs):
        _shared_band(rows, start, stop, jobs, answers)
    elif volume == len(jobs) * length or all(
            rows[i - 1][0] <= rows[i][0] for i in range(start + 1, stop)):
        # Sorting the whole span is safe for a shared interval. For keys
        # already in order the stable sort also preserves every subinterval.
        _, _, keys, sums = _pack(list(rows[start:stop]))
        for request in jobs:
            left, right, lo, hi = request
            i = bisect_left(keys, lo, left - start, right - start)
            j = bisect_left(keys, hi, i, right - start)
            answers[request] = j - i, sums[j] - sums[i]
    else:
        levels = _levels(rows, start, stop, jobs, volume)
        for request in jobs:
            answers[request] = _query(rows, start, levels, request)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

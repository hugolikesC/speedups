"""Batch position and key ranges by sweeping the requested key boundaries."""

from bisect import bisect_right
from itertools import accumulate


def _scan(rows, request):
    left, right, low, high = request
    count = total = 0
    for key, weight in rows[left:right]:
        if low <= key < high:
            count += 1
            total += weight
    return count, total


def _sweep(rows, jobs, answers):
    events = {}
    # Initially each boundary stores the furthest end of a window starting there.
    rank = {}
    for job in jobs:
        left, right, low, high = job
        events.setdefault(low, []).append(job)
        events.setdefault(high, []).append(job)
        rank[left] = max(right, rank.get(left, 0))
        rank.setdefault(right, right)

    # Every request takes a complete cell or none of it. Omit uncovered gaps.
    cells = []
    start = end = 0
    for point in sorted(rank):
        if start < end:
            cells.append((start, point))
        end = max(end, rank[point])
        rank[point] = len(cells)
        start = point

    bounds = sorted(events)
    floor, ceiling = bounds[0], bounds[-1]
    additions = [[] for _ in bounds]
    # The low bits hold a count without carrying into the signed weight sum.
    shift = len(rows).bit_length()
    mask = (1 << shift) - 1
    for cell, (left, right) in enumerate(cells, 1):
        for key, weight in rows[left:right]:
            if floor <= key < ceiling:
                step = bisect_right(bounds, key)
                additions[step].append((cell, (weight << shift) + 1))

    steps = sum(map(bool, additions))
    if not steps:
        return
    size = len(cells)
    tree = [0] * (size + 1)
    # Rebuild prefixes only if all passes together fit a linear budget.
    dense = size * steps <= 2 * (len(rows) + len(jobs))
    prefix = tree
    for threshold, batch in zip(bounds, additions):
        if dense:
            if batch:
                for pos, value in batch:
                    tree[pos] += value
                prefix = list(accumulate(tree))
        else:
            for pos, value in batch:
                while pos <= size:
                    tree[pos] += value
                    pos += pos & -pos

        for job in events[threshold]:
            a, b = rank[job[0]], rank[job[1]]
            if dense:
                part = prefix[b] - prefix[a]
            else:
                # The two Fenwick prefix paths cancel above their first meeting.
                part = 0
                while b > a:
                    part += tree[b]
                    b &= b - 1
                while a > b:
                    part -= tree[a]
                    a &= a - 1
            if job[2] == threshold:
                answers[job] = part
            else:
                part -= answers[job]
                answers[job] = (part & mask, part >> shift)


def solve(rows, requests):
    if not requests:
        return ()
    if not rows:
        return ((0, 0),) * len(requests)

    one = requests[0]
    if one == requests[-1] and requests.count(one) == len(requests):
        pair = _scan(rows, one) if one[0] < one[1] and one[2] < one[3] else (0, 0)
        return (pair,) * len(requests)

    answers = dict.fromkeys(requests, (0, 0))
    jobs = []
    work = 0
    first, last = len(rows), 0
    for job in answers:
        left, right, low, high = job
        if left < right and low < high:
            jobs.append(job)
            work += right - left
            first = min(first, left)
            last = max(last, right)

    if not jobs:
        return ((0, 0),) * len(requests)
    span = last - first
    if work <= (span + 2 * len(jobs)) * span.bit_length():
        for job in jobs:
            answers[job] = _scan(rows, job)
    else:
        _sweep(rows, jobs, answers)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

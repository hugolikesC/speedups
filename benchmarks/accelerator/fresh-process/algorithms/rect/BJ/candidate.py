"""Offline weighted range counting with a level-at-a-time wavelet matrix."""

from bisect import bisect_left, bisect_right
from itertools import accumulate
from operator import itemgetter


def _scan(rows, left, right, lo, hi):
    if lo >= hi:
        return 0, 0
    count = total = 0
    for key, weight in rows[left:right]:
        if lo <= key < hi:
            count += 1
            total += weight
    return count, total


def _one_window(rows, jobs, answers):
    ordered = sorted(rows, key=itemgetter(0))
    keys = list(map(itemgetter(0), ordered))
    sums = list(accumulate(map(itemgetter(1), ordered), initial=0))
    for job in jobs:
        a = bisect_left(keys, job[2])
        b = bisect_left(keys, job[3], a)
        answers[job] = b - a, sums[b] - sums[a]


def _levels(layer, bit, mask, events, totals):
    while events and bit > 1:
        zeros, ones = [], []
        prefix = [0]
        value = 0
        for pair in layer:
            if pair[0] & bit:
                ones.append(pair)
            else:
                zeros.append(pair)
                value += pair[1]
            prefix.append(value)

        # The low bits of a packed prefix are also its zero rank.
        split = len(zeros)
        remaining = []
        for cut, left, right, index in events:
            a, b = prefix[left], prefix[right]
            if cut >= bit:
                totals[index] += b - a
                cut -= bit
                if not cut:
                    continue
                left += split - (a & mask)
                right += split - (b & mask)
            else:
                left, right = a & mask, b & mask
            if left != right:
                remaining.append((cut, left, right, index))
        zeros.extend(ones)
        layer, events = zeros, remaining
        bit >>= 1

    # Every remaining cut is one. No final partition is needed.
    if events:
        prefix = list(accumulate((0 if code & 1 else x for code, x in layer), initial=0))
        for _, left, right, index in events:
            totals[index] += prefix[right] - prefix[left]


def _matrix(rows, origin, jobs, answers):
    shift = len(rows).bit_length()
    mask = (1 << shift) - 1
    edges = sorted({x for job in jobs for x in job[2:]})
    if len(edges) == 2:
        # Every nonempty request has the same value range.
        lo, hi = edges
        values = ((w << shift) + 1 if lo <= k < hi else 0 for k, w in rows)
        sums = list(accumulate(values, initial=0))
        for job in jobs:
            result = sums[job[1] - origin] - sums[job[0] - origin]
            answers[job] = result & mask, result >> shift
        return

    # Ranks count occupied bands strictly before each band. A key at
    # edges[i] belongs to band i+1, so the cut for that edge is ranks[i+1].
    bands = [bisect_right(edges, key) for key, _ in rows]
    occupied = [0] * (len(edges) + 2)
    for band in bands:
        occupied[band + 1] = 1
    ranks = list(accumulate(occupied))
    cuts = dict(zip(edges, ranks[1:]))
    classes = ranks[-1]

    totals = [0] * len(jobs)
    events = []
    full = None
    for i, (left, right, lo, hi) in enumerate(jobs):
        lower, upper = cuts[lo], cuts[hi]
        if lower == upper:
            continue
        left -= origin
        right -= origin
        if upper == classes:
            if full is None:
                full = list(accumulate(map(itemgetter(1), rows), initial=0))
            totals[i] = ((full[right] - full[left]) << shift) + right - left
        else:
            events.append((upper, left, right, i))
        if lower:
            # Reverse endpoints to subtract the lower prefix.
            events.append((lower, right, left, i))

    if events:
        layer = [(ranks[b], (row[1] << shift) + 1) for b, row in zip(bands, rows)]
        bit = 1 << ((classes - 1).bit_length() - 1)
        del full, bands, ranks, occupied, edges, cuts
        _levels(layer, bit, mask, events, totals)
    for job, value in zip(jobs, totals):
        answers[job] = value & mask, value >> shift


def solve(rows, requests):
    if not requests:
        return ()
    if not rows:
        return ((0, 0),) * len(requests)
    if len(requests) == 1:
        return (_scan(rows, *requests[0]),)
    answers = dict.fromkeys(requests)
    if len(answers) == 1:
        return (_scan(rows, *requests[0]),) * len(requests)
    jobs = []
    work = 0
    start, stop = len(rows), 0
    for job in answers:
        left, right, lo, hi = job
        if left == right or lo >= hi:
            answers[job] = (0, 0)
        elif right - left <= 16:
            answers[job] = _scan(rows, *job)
        else:
            jobs.append(job)
            start = min(start, left)
            stop = max(stop, right)
            work += right - left

    if jobs:
        span = stop - start
        # At most two cuts per job, so this bounds a full pass per bit.
        if work <= span * (2 * len(jobs)).bit_length():
            for job in jobs:
                answers[job] = _scan(rows, *job)
        elif work == span * len(jobs):
            _one_window(rows[start:stop], jobs, answers)
        else:
            _matrix(rows[start:stop], start, jobs, answers)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

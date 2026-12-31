"""Batch counts and signed sums over half-open position and key ranges."""

from bisect import bisect_right
from itertools import accumulate
from operator import itemgetter


def _scan(rows, query):
    left, right, lo, hi = query
    count = total = 0
    if lo < hi:
        for key, weight in rows[left:right]:
            if lo <= key < hi:
                count += 1
                total += weight
    return count, total


def _sweep(rows, jobs, start, end, answers):
    # A packed prefix is (weight sum) * 2**shift + count.
    shift = (end - start).bit_length()
    mask = (1 << shift) - 1
    cuts = sorted({v for q in jobs for v in (q[2], q[3])})
    m = len(cuts)
    if m == 2:
        lo, hi = cuts
        prefix = [0]
        value = 0
        for key, weight in rows[start:end]:
            if lo <= key < hi:
                value += (weight << shift) + 1
            prefix.append(value)
        for q in jobs:
            value = prefix[q[1] - start] - prefix[q[0] - start]
            answers[q] = value & mask, value >> shift
        return

    ranks = {cut: i for i, cut in enumerate(cuts)}
    bands = []
    active = [0] * (m + 1)
    for q in jobs:
        a, b = ranks[q[2]], ranks[q[3]]
        bands.append((a, b, q))
        active[a + 1] += 1
        active[b + 1] -= 1
    del ranks

    # With low overlap on the key axis, each row can go straight to its
    # candidate requests. The bound also limits the total size of the lists.
    if max(accumulate(active)) <= 2:
        owners = [[] for _ in range(m + 1)]
        for a, b, q in bands:
            for i in range(a + 1, b + 1):
                owners[i].append(q)
        for i, (key, weight) in enumerate(rows[start:end], start):
            for q in owners[bisect_right(cuts, key)]:
                if q[0] <= i < q[1]:
                    answers[q] += (weight << shift) + 1
        for q in jobs:
            value = answers[q]
            answers[q] = value & mask, value >> shift
        return

    events = {}
    for event in bands:
        q = event[2]
        if q[0] != start:
            events.setdefault(q[0], []).append(event)
        events.setdefault(q[1], []).append(event)

    # Rebuild small histograms only when their total size is linear.
    rebuild = m * len(events) <= 2 * (end - start + len(jobs))
    tree = [0] * (m + 1)
    if not rebuild:
        # A key in [cuts[i-1], cuts[i]) maps to bin i. Ignore unused bins.
        live = 0
        up = [0] * m
        down = [0] * m
        for i in range(1, m):
            live += active[i]
            active[i] = i if live else 0
            down[i] = i & (i - 1)
            parent = i + (i & -i)
            if parent < m:
                up[i] = parent
        active[m] = 0

    cursor = start
    for position in sorted(events):
        if rebuild:
            for key, weight in rows[cursor:position]:
                tree[bisect_right(cuts, key)] += (weight << shift) + 1
            prefix = list(accumulate(tree))
        else:
            for key, weight in rows[cursor:position]:
                i = active[bisect_right(cuts, key)]
                if i:
                    delta = (weight << shift) + 1
                    while i:
                        tree[i] += delta
                        i = up[i]
        cursor = position
        for a, b, q in events[position]:
            if rebuild:
                value = prefix[b] - prefix[a]
            else:
                # Cancel the shared part of the two Fenwick prefix paths.
                value = 0
                while b > a:
                    value += tree[b]
                    b = down[b]
                while a > b:
                    value -= tree[a]
                    a = down[a]
            if position == q[0]:
                answers[q] = value
            else:
                value -= answers[q]  # Zero if this window starts at start.
                answers[q] = value & mask, value >> shift


def _region(rows, jobs, start, end, work, answers):
    # Charge setup against the work of scanning these overlapping windows.
    bits = len(jobs).bit_length()
    if work <= (bits + 3) * (end - start) + 5 * bits * len(jobs):
        for q in jobs:
            answers[q] = _scan(rows, q)
    else:
        _sweep(rows, jobs, start, end, answers)


def solve(rows, requests):
    if not requests:
        return ()
    if not rows:
        return ((0, 0),) * len(requests)
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        return (_scan(rows, first),) * len(requests)

    answers = dict.fromkeys(requests, 0)
    pending = []
    for q in answers:
        left, right, lo, hi = q
        if left == right or lo >= hi:
            answers[q] = (0, 0)
        elif right - left <= 64 or len(answers) <= 8:
            answers[q] = _scan(rows, q)
        else:
            pending.append(q)

    if pending:
        pending.sort(key=itemgetter(0))
        start, end = pending[0][:2]
        part = work = 0
        for i, q in enumerate(pending):
            left, right = q[0], q[1]
            if left >= end:
                _region(rows, pending[part:i], start, end, work, answers)
                start, part, work = left, i, 0
            end = max(end, right)
            work += right - left
        _region(rows, pending[part:], start, end, work, answers)

    return tuple(map(answers.__getitem__, requests))

"""Batch half-open rectangle counts and weighted sums on a sequence."""

from bisect import bisect_left
from itertools import accumulate
from operator import itemgetter


def _scan(rows, query):
    l, r, lo, hi = query
    if lo >= hi:
        return (0, 0)
    count = total = 0
    for key, weight in rows[l:r]:
        if lo <= key < hi:
            count += 1
            total += weight
    return count, total


def _packed(rows, base, plans, cuts, codes, bits, unit, answers):
    width = bits + len(rows).bit_length()
    mask = (1 << width) - 1
    shifts = {cut: i * width for i, cut in enumerate(reversed(cuts))}

    # Keep the wide running value only at positions needed by a request.
    prefix = [None] * (len(rows) + 1)
    for query, _, _ in plans:
        prefix[query[0] - base] = prefix[query[1] - base] = True
    prefix[0] = running = 0
    for i, (key, weight) in enumerate(rows, 1):
        running += codes.get(key, 0) * (unit + weight)
        if prefix[i] is not None:
            prefix[i] = running

    # Each field grows with position and with cut rank, so neither subtraction borrows.
    for query, left, right in plans:
        delta = prefix[query[1] - base] - prefix[query[0] - base]
        value = ((delta >> shifts[right]) - (delta >> shifts[left])) & mask
        count = value >> bits
        answers[query] = (count, value - count * unit)


def _sweep(rows, base, plans, cuts, codes, bits, unit, answers):
    # One Fenwick tree entry stores the same count and weight as a packed digit.
    rank = {cut: i for i, cut in enumerate(cuts)}
    events = []
    for query, left, right in plans:
        a, b = rank[left], rank[right]
        events.append((query[0], a, b, query))
        events.append((query[1], a, b, query))
    events.sort(key=itemgetter(0))

    size = len(cuts)
    tree = [0] * size
    pos = base
    for stop, a, b, query in events:
        while pos < stop:
            key, weight = rows[pos - base]
            pos += 1
            i = codes.get(key)
            if i is None:
                continue
            value = unit + weight
            while i < size:
                tree[i] += value
                i += i & -i

        # The two prefix sums cancel once the walks reach a shared node.
        value = 0
        while a != b:
            if a < b:
                value += tree[b]
                b &= b - 1
            else:
                value -= tree[a]
                a &= a - 1
        if stop == query[0]:
            answers[query] = value
        else:
            value -= answers[query]
            count = value >> bits
            answers[query] = (count, value - count * unit)


def _index(rows, base, jobs, answers):
    keys = sorted(set(map(itemgetter(0), rows)))
    plans = []
    cuts = set()
    for query in jobs:
        a = bisect_left(keys, query[2])
        b = bisect_left(keys, query[3])
        if a == b:
            answers[query] = (0, 0)
        else:
            plans.append((query, a, b))
            cuts.add(a)
            cuts.add(b)
    if not plans:
        return
    if cuts == {0, len(keys)}:
        sums = list(accumulate(map(itemgetter(1), rows), initial=0))
        for query, _, _ in plans:
            l, r = query[:2]
            answers[query] = (r - l, sums[r - base] - sums[l - base])
        return

    # Group adjacent keys that no query separates. Each field holds the sum
    # of biased weights below its count, with enough space for every row.
    cuts = sorted(cuts)
    groups = len(cuts) - 1
    count_bits = len(rows).bit_length()
    bits = 32 + count_bits
    unit = (1 << bits) + (1 << 31)
    width = bits + count_bits
    snapshots = min(len(rows) + 1, 2 * len(plans))
    # Cap the total digit payload at eight MiB before any wide allocations.
    packed = groups <= 24 and snapshots * groups * width <= 8 * 1024**2 * 8

    codes = {}
    code = 0
    for i in range(groups, 0, -1):
        # The low digit covers all groups, the next omits the last, and so on.
        code = (code << width) + 1 if packed else i
        for key in keys[cuts[i - 1]:cuts[i]]:
            codes[key] = code
    del keys
    method = _packed if packed else _sweep
    method(rows, base, plans, cuts, codes, bits, unit, answers)


def solve(rows, requests):
    """Count and sum rows in each half-open position and key rectangle."""
    if not requests:
        return ()
    if not rows:
        return ((0, 0),) * len(requests)
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        return (_scan(rows, requests[0]),) * len(requests)

    answers = dict.fromkeys(requests)
    jobs = []
    start, stop, work = len(rows), 0, 0
    for query in answers:
        l, r, lo, hi = query
        if l == r or lo >= hi:
            answers[query] = (0, 0)
        elif r - l <= 16:
            answers[query] = _scan(rows, query)
        else:
            jobs.append(query)
            if l < start:
                start = l
            if r > stop:
                stop = r
            work += r - l

    if jobs:
        if work <= 6 * (stop - start):
            for query in jobs:
                answers[query] = _scan(rows, query)
        else:
            _index(rows[start:stop], start, jobs, answers)
    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

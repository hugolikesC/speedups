"""Batch range summaries using an implicit binary tree over adaptive blocks."""

from itertools import pairwise
from math import isqrt
from operator import itemgetter


def _direct(part):
    if not part:
        return None, None, 0
    if len(part) == 1:
        return (part[0],) * 3
    return min(part), max(part), sum(part)


def _cuts(queries, capacity):
    # Align leaves to every query if doing so costs no more tree nodes.
    points = set()
    for left, right in queries:
        points.add(left)
        points.add(right)
        if len(points) > capacity + 1:
            return None
    return sorted(points)


def _index(values, cuts):
    low, high, prefix = [], [], [0]
    for left, right in pairwise(cuts):
        block = values[left:right]
        low.append(min(block))
        high.append(max(block))
        prefix.append(prefix[-1] + sum(block))

    # One leaf or two siblings use their own extrema directly.
    levels = [(low, high)] * 2
    count = len(low)
    half = 2
    while half < count:
        lows, highs = [None] * count, [None] * count
        for cut in range(half, count, 2 * half):
            # Extend a left suffix and a right prefix away from this split.
            for side in (range(cut - 1, cut - half - 1, -1),
                         range(cut, min(cut + half, count))):
                lo = low[side.start]
                hi = high[side.start]
                for i in side:
                    if low[i] < lo:
                        lo = low[i]
                    if high[i] > hi:
                        hi = high[i]
                    lows[i] = lo
                    highs[i] = hi
        levels.append((lows, highs))
        half *= 2
    return levels, prefix


def _answer(values, queries, answers, start, end):
    span = end - start
    depth_cost = span * span.bit_length()
    count = len(queries)
    # The first term ensures that leaf count times tree depth is at most
    # span + count. The square root balances setup against edge scanning.
    width = max(1 + depth_cost // (span + count), isqrt(2 * depth_cost // count))
    cuts = _cuts(queries, span // width) if width > 1 else range(start, end + 1)
    if cuts is not None:
        positions = {x: i for i, x in enumerate(cuts)}
        levels, prefix = _index(values, cuts)
        for query in queries:
            i = positions[query[0]]
            j = positions[query[1]] - 1
            lows, highs = levels[(i ^ j).bit_length()]
            answers[query] = (min(lows[i], lows[j]), max(highs[i], highs[j]),
                              prefix[j + 1] - prefix[i])
        return

    # No room for every cut. Index complete regular leaves and scan the edges.
    levels, prefix = _index(values, range(start, end + 1, width))
    for query in queries:
        left, right = query
        i = (left - start + width - 1) // width
        j = (right - start) // width
        if i >= j:
            answers[query] = _direct(values[left:right])
            continue

        total = prefix[j] - prefix[i]
        last = j - 1
        lows, highs = levels[(i ^ last).bit_length()]
        if right - left == (j - i) * width:
            lo = min(lows[i], lows[last])
            hi = max(highs[i], highs[last])
        else:
            edge = values[left:start + i * width] + values[start + j * width:right]
            lo = min(lows[i], lows[last], min(edge))
            hi = max(highs[i], highs[last], max(edge))
            total += sum(edge)
        answers[query] = lo, hi, total


def solve(values, requests):
    if not requests:
        return ()
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        left, right = requests[0]
        return (_direct(values[left:right]),) * len(requests)

    answers = dict.fromkeys(requests)
    pending = []
    start, end, work = len(values), 0, 0
    for query in answers:
        left, right = query
        length = right - left
        if length <= 16:
            answers[query] = _direct(values[left:right])
        else:
            pending.append(query)
            if left < start:
                start = left
            if right > end:
                end = right
            work += length

    if pending:
        if work <= 2 * (end - start):
            for query in pending:
                left, right = query
                answers[query] = _direct(values[left:right])
        else:
            _answer(values, pending, answers, start, end)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return itemgetter(*requests)(answers)

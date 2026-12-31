"""Exact range summaries with a sparse table over blocks."""

from itertools import accumulate, islice
from math import isqrt
from operator import ge, le


def _scan(values, left, right):
    if left == right:
        return None, None, 0
    if right == left + 1:
        value = values[left]
        return value, value, value
    window = values[left:right]
    return min(window), max(window), sum(window)


def _sparse(data, size, longest):
    lows, highs = [], []
    for start in range(0, len(data), size):
        block = data[start:start + size]
        lows.append(min(block))
        highs.append(max(block))

    levels = [(lows, highs)]
    step = 1
    while 2 * step * size <= longest:
        lows = [x if x < y else y for x, y in zip(lows, lows[step:])]
        highs = [x if x > y else y for x, y in zip(highs, highs[step:])]
        levels.append((lows, highs))
        step *= 2
    return levels


def _batch(values, queries):
    if len(queries) <= 4:
        return tuple(_scan(values, l, r) for l, r in queries)

    start, stop = len(values), 0
    work = count = longest = 0
    for left, right in queries:
        length = right - left
        if length > 16:
            work += length
            count += 1
            if length > longest:
                longest = length
            if left < start:
                start = left
            if right > stop:
                stop = right

    span = stop - start if count else 0
    # Larger blocks reduce setup for sparse batches. The bit-length floor
    # bounds the total number of stored block summaries by O(span).
    size = max(16, span.bit_length(), isqrt(256 * span // count)) if count else 0
    if work <= 4 * span + count * size:
        return tuple(_scan(values, l, r) for l, r in queries)

    data = values[start:stop]
    prefix = list(accumulate(data, initial=0))
    direction = le if data[0] <= data[-1] else ge
    ordered = all(map(direction, data, islice(data, 1, None)))
    if not ordered:
        levels = _sparse(data, size, longest)
        mins, maxes = levels[0]

    answers = []
    for left, right in queries:
        if right - left <= 16:
            answers.append(_scan(values, left, right))
            continue
        l, r = left - start, right - start
        total = prefix[r] - prefix[l]
        if ordered:
            x, y = data[l], data[r - 1]
            answers.append((x, y, total) if x <= y else (y, x, total))
            continue

        # Whole blocks have indices in [a, b). Cover them with two spans.
        a, b = (l + size - 1) // size, r // size
        if a >= b:
            window = data[l:r]
            answers.append((min(window), max(window), total))
            continue
        level = (b - a).bit_length() - 1
        lows, highs = levels[level]
        last = b - (1 << level)
        x, y = lows[a], lows[last]
        low = x if x < y else y
        x, y = highs[a], highs[last]
        high = x if x > y else y

        # A partial block cannot beat the bounds of its enclosing block.
        first_edge, last_edge = a * size, b * size
        if l < first_edge:
            if mins[a - 1] < low:
                low = min(low, min(data[l:first_edge]))
            if maxes[a - 1] > high:
                high = max(high, max(data[l:first_edge]))
        if r > last_edge:
            if mins[b] < low:
                low = min(low, min(data[last_edge:r]))
            if maxes[b] > high:
                high = max(high, max(data[last_edge:r]))
        answers.append((low, high, total))
    return tuple(answers)


def solve(values, requests):
    if not requests:
        return ()
    if len(requests) == 1:
        return (_scan(values, *requests[0]),)
    distinct = dict.fromkeys(requests)
    if len(distinct) == 1:
        return (_scan(values, *requests[0]),) * len(requests)
    if len(distinct) == len(requests):
        del distinct
        return _batch(values, requests)
    distinct.update(zip(distinct, _batch(values, distinct)))
    return tuple(map(distinct.__getitem__, requests))

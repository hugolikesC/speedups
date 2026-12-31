"""Batch min, max and sum with shared scans of monotone windows."""

from collections import deque
from math import isqrt
from operator import itemgetter


def _scan(values, left, right):
    if left == right:
        return None, None, 0
    if right == left + 1:
        x = values[left]
        return x, x, x
    piece = values[left:right]
    return min(piece), max(piece), sum(piece)


def _sweep(values, windows, answers):
    # Distinct starts in increasing order. Save the running sum at each one.
    before = dict.fromkeys(map(itemgetter(0), windows))
    starts = iter(before)
    cut = next(starts)
    lows, highs = deque(), deque()
    pos = total = 0
    sentinel = len(values)
    for window in windows:
        left, right = window
        while lows and lows[0][0] <= left:
            lows.popleft()
        while highs and highs[0][0] <= left:
            highs.popleft()
        if pos < left:
            pos = left  # No window in this pass uses the gap.

        # No later endpoint can split the interior of an emitted piece.
        while pos < right:
            if pos == cut:
                before[cut] = total
                cut = next(starts, sentinel)
            stop = cut if cut < right else right
            if stop == pos + 1:
                low = high = subtotal = values[pos]
            else:
                low, high, subtotal = _scan(values, pos, stop)
            total += subtotal
            while lows and lows[-1][1] >= low:
                lows.pop()
            while highs and highs[-1][1] <= high:
                highs.pop()
            lows.append((stop, low))
            highs.append((stop, high))
            pos = stop
        answers[window] = lows[0][1], highs[0][1], total - before[left]


def _indexed(values, windows, answers, base, span):
    # Keep the sparse table linear and use wider blocks for sparse workloads.
    bits = span.bit_length()
    width = max(bits, isqrt(span * bits // len(windows)))
    low, high, prefix = [], [], [0]
    for pos in range(base, base + span - width + 1, width):
        a, b, s = _scan(values, pos, pos + width)
        low.append(a)
        high.append(b)
        prefix.append(prefix[-1] + s)

    levels = [(low, high)]
    step = 1
    while step < len(low):
        low = list(map(min, low, low[step:]))
        high = list(map(max, high, high[step:]))
        levels.append((low, high))
        step *= 2

    for window in windows:
        left, right = window
        first = (left - base + width - 1) // width
        end = (right - base) // width
        if end <= first:
            answers[window] = _scan(values, left, right)
            continue
        # Two overlapping power-of-two ranges cover all complete blocks.
        level = (end - first).bit_length() - 1
        last = end - (1 << level)
        low, high = levels[level]
        a = min(low[first], low[last])
        b = max(high[first], high[last])
        s = prefix[end] - prefix[first]
        fringe = values[left:base + first * width] + values[base + end * width:right]
        if fringe:
            a, b, s = min(a, min(fringe)), max(b, max(fringe)), s + sum(fringe)
        answers[window] = a, b, s


def _batch(values, windows, answers):
    windows.sort()
    passes = []
    for window in windows:
        for group in passes:
            if group[-1][1] <= window[1]:
                group.append(window)
                break
        else:
            if len(passes) == 3:
                base = windows[0][0]
                span = max(r for _, r in windows) - base
                if sum(r - l for l, r in windows) > 2 * span:
                    _indexed(values, windows, answers, base, span)
                else:
                    for pair in windows:
                        answers[pair] = _scan(values, *pair)
                return
            passes.append([window])
    for group in passes:
        # With both endpoints monotone, consecutive overlaps count all revisits.
        revisits = previous = 0
        for left, right in group:
            if left < previous:
                revisits += previous - left
            previous = right
        if revisits > 24 * len(group):
            _sweep(values, group, answers)
        else:
            for pair in group:
                answers[pair] = _scan(values, *pair)


def solve(values, requests):
    if not requests:
        return ()
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        return (_scan(values, *first),) * len(requests)

    answers = dict.fromkeys(requests)
    windows = []
    for window in answers:
        left, right = window
        if right - left <= 32:
            answers[window] = _scan(values, left, right)
        else:
            windows.append(window)
    if windows:
        _batch(values, windows, answers)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

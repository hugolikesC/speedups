"""Local cancellation by overlap algebra and sorted endpoint matching."""

from itertools import accumulate, pairwise
from math import isqrt
from operator import mul


def _prefix_filters(samples, requests):
    prefix = list(accumulate(map(mul, samples, samples), initial=0))
    answers = []
    for start, width, stride, taps in requests:
        if not width:
            answers.append(0)
            continue
        value = 0
        for w in taps:
            if w:
                value += w * (prefix[start + width] - prefix[start])
            start += stride
        answers.append(value)
    return tuple(answers)


def _filters(samples, requests):
    # Budget one dense pass. None selects individual windows. Otherwise
    # store the coefficient of the final window in a telescoping sum.
    budget = len(samples)
    plans = []
    for _, width, stride, taps in requests:
        if not taps or not width:
            plans.append(None)
            continue
        raw = width * (len(taps) - taps.count(0))
        total = sum(taps)
        strips = 2 * stride * (len(taps) - 1) + (width if total else 0)
        if raw <= strips:
            budget -= raw
            plans.append(None)
        else:
            budget -= strips
            plans.append(total)
        if budget < 0:
            return _prefix_filters(samples, requests)

    answers = []
    for (start, width, stride, taps), total in zip(requests, plans):
        if not width or not taps:
            answers.append(0)
            continue
        value = 0
        if total is None:
            for weight in taps:
                if weight:
                    part = samples[start:start + width]
                    value += weight * sum(map(mul, part, part))
                start += stride
        elif not stride:
            if total:
                part = samples[start:start + width]
                value = total * sum(map(mul, part, part))
        else:
            # B(a) - B(b) equals the left strip minus the right strip
            # even if the two windows do not overlap. Skip zero taps.
            previous = start
            active = taps[0]
            for weight in taps[1:]:
                start += stride
                if weight:
                    if active:
                        left = samples[previous:start]
                        right = samples[previous + width:start + width]
                        value += active * (sum(map(mul, left, left)) - sum(map(mul, right, right)))
                    previous = start
                    active += weight
            if total:
                part = samples[previous:previous + width]
                value += total * sum(map(mul, part, part))
        answers.append(value)
    return tuple(answers)


def _html(s, count=1):
    return (len(s) + count * 8 + 4 * s.count("&")
            + 3 * (s.count("<") + s.count(">"))
            + 5 * (s.count("'") + s.count('"')))


def _leg(u, v):
    dx, dy = u[0] - v[0], u[1] - v[1]
    return isqrt(dx * dx + dy * dy)


def _collect(points, path, starts, ends):
    """Adjacent connectors are ordinary edges, even when traversed backward."""
    cost = 0
    last = None
    for a, b in path:
        if last is not None and last != a:
            if abs(last - a) == 1:
                starts.append(min(last, a))
                ends.append(max(last, a))
            else:
                cost += _leg(points[last], points[a])
        if a < b:
            starts.append(a)
            ends.append(b)
        elif b < a:
            starts.append(b)
            ends.append(a)
        last = b
    return cost


def _differences(data, requests, book):
    prefix = None
    budget = len(data) if book else len(data) - 1
    answers = []
    for old, new in requests:
        starts, ends = [], []
        if book:
            offset = 0
            for a, b in old:
                ends.append(a)
                starts.append(b)
            for a, b in new:
                starts.append(a)
                ends.append(b)
        else:
            offset = _collect(data, new, starts, ends) - _collect(data, old, ends, starts)

        if prefix is None:
            starts.sort()
            ends.sort()
            value = 0
            if book:
                add, remove, last = [], [], 0
            for a, b in zip(starts, ends):
                if a == b:
                    continue
                budget -= abs(b - a)
                if budget < 0:
                    # Recompute this answer via the index, discarding partial work.
                    terms = map(_html, data) if book else (_leg(p, q) for p, q in pairwise(data))
                    prefix = list(accumulate(terms, initial=0))
                    break
                if book:
                    lo, hi, group = (a, b, add) if a < b else (b, a, remove)
                    if lo < last:
                        # Flush before overlap so an aggregate string never
                        # contains multiple copies of a large paragraph.
                        value += _html("".join(add), len(add)) - _html("".join(remove), len(remove))
                        add.clear()
                        remove.clear()
                    group.extend(data[lo:hi])
                    last = hi
                else:
                    lo, hi = (a, b) if a < b else (b, a)
                    x, y = data[lo]
                    length = 0
                    for i in range(lo + 1, hi + 1):
                        u, v = data[i]
                        dx, dy = u - x, v - y
                        length += isqrt(dx * dx + dy * dy)
                        x, y = u, v
                    value += length if a < b else -length
            if prefix is None:
                if book:
                    value += _html("".join(add), len(add)) - _html("".join(remove), len(remove))
                answers.append(offset + value)
                continue

        for a, b in zip(starts, ends):
            offset += prefix[b] - prefix[a]
        answers.append(offset)
    return tuple(answers)


def competitor(payload):
    kind, data, requests = payload
    if kind == "signal":
        return _filters(data, requests)
    if kind == "book":
        return _differences(data, requests, True)
    if kind == "trail":
        return _differences(data, requests, False)
    raise ValueError("unknown application")

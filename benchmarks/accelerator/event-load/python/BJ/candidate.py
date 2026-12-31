"""Exact load durations from signed changes at interval boundaries."""

from math import gcd
from operator import itemgetter


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, w = events[0]
        length = b - a
        if not length or not w:
            return ((0, horizon),)
        if length == horizon:
            return ((w, length),)
        used = w, length
        idle = 0, horizon - length
        return (used, idle) if w < 0 else (idle, used)

    load = previous = 0
    if horizon <= 2 * n:
        # One time slot costs no more entries than the two endpoints per job.
        delta = [0] * (horizon + 1)
        for a, b, w in events:
            delta[a] += w
            delta[b] -= w
        spans = []
        append = spans.append
        for time, change in enumerate(delta):
            if change:
                if time != previous:
                    append((load, time - previous))
                    previous = time
                load += change
    else:
        # Sort by the time alone. Equal-time changes can arrive in any order.
        spans = []
        append = spans.append
        for a, b, w in events:
            if w and a != b:
                append((a, w))
                append((b, -w))
        spans.sort(key=itemgetter(0))
        # At most one completed span per consumed change. Reuse the consumed
        # prefix and leave every unread endpoint untouched.
        written = 0
        for time, change in spans:
            if time != previous:
                spans[written] = load, time - previous
                written += 1
                previous = time
            load += change
        del spans[written:]

    if previous < horizon:
        spans.append((load, horizon - previous))
    if len(spans) == 1:
        return tuple(spans)

    low = min(spans)[0]
    high = max(spans)[0]
    if low == high:
        return ((low, horizon),)
    spread = high - low
    budget = 2 * len(spans)
    if spread < budget:
        totals = [0] * (spread + 1)
        for level, duration in spans:
            totals[level - low] += duration
        return tuple((level, d) for level, d in enumerate(totals, low) if d)

    # Whole packs, for example, can give a compact index in units other
    # than one. The running divisor can only decrease. Stop as soon as
    # even that divisor would need too many slots.
    unit = spread
    cutoff = spread // budget
    for level, _ in spans:
        unit = gcd(unit, level - low)
        if unit <= cutoff:
            break
    else:
        totals = [0] * (spread // unit + 1)
        for level, duration in spans:
            totals[(level - low) // unit] += duration
        return tuple((low + i * unit, d) for i, d in enumerate(totals) if d)

    # Sparse loads can be billions apart. Group the occupied levels only.
    spans.sort(key=itemgetter(0))
    result = []
    current = low
    elapsed = 0
    for level, duration in spans:
        if level != current:
            result.append((current, elapsed))
            current, elapsed = level, duration
        else:
            elapsed += duration
    result.append((current, elapsed))
    return tuple(result)

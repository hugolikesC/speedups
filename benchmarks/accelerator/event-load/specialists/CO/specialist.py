"""Histogram for the fixed station lighting roster."""

from collections import defaultdict


def _group_days(events):
    # A new station-day always opens with a strip shift at offset zero.
    # Other entries for that bank follow immediately, even if unsorted.
    days = {}
    base = limit = -1
    for row in events:
        start = row[0]
        if start < base or start >= limit:
            base = start
            limit = base + 96
            bucket = days.get(base)
            if bucket is None:
                bucket = days[base] = []
        bucket.append(row)
    return days


def _shared(base, rows, times):
    # Even the latest cleaning shift ends at day offset 72 + 4.
    change = [0] * 77
    for a, b, w in rows:
        change[a - base] += w
        change[b - base] -= w
    level = last = 0
    for t, delta in enumerate(change):
        if delta:
            if level:
                times[level] += t - last
            last = t
            level += delta


def solve(horizon, events):
    if horizon == 0:
        return ()
    if not events:
        return ((0, horizon),)

    times = defaultdict(int)
    if horizon <= 96:
        days = ((0, events),)
    else:
        days = _group_days(events).items()

    for base, rows in days:
        count = len(rows)
        # Every new bank begins with two base shifts unless cut short.
        # Within five rows a second bank must put a base shift in the
        # third or the final position.
        if count > 5 or (count >= 3 and (rows[2][0] == base or rows[-1][0] == base)):
            _shared(base, rows, times)
            continue

        _, close, strips = rows[0]
        if count == 1:
            times[strips] += close - base
            continue

        _, clean, landing = rows[1]
        if clean > close:
            times[landing] += clean - close
        full = strips + landing
        ordinary = close - base

        # The only overlapping adjustments are weekend daylight [a,b)
        # and weekend traffic [c,d), with a <= c < b <= d after clipping.
        if count == 4 and rows[2][0] <= rows[3][0] < rows[2][1]:
            a, b, shade = rows[2]
            c, d, extra = rows[3]
            if a < c:
                times[full + shade] += c - a
            times[full + shade + extra] += b - c
            if b < d:
                times[full + extra] += d - b
            ordinary -= d - a
        else:
            for a, b, adjustment in rows[2:]:
                times[full + adjustment] += b - a
                ordinary -= b - a
        if ordinary:
            times[full] += ordinary

    idle = horizon - sum(times.values())
    if idle:
        times[0] += idle
    return tuple(sorted(times.items()))

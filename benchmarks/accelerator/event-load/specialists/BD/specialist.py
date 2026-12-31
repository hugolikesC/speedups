"""Desk demand from a project review ledger."""

from collections import Counter, defaultdict
from itertools import accumulate, islice


def _paired(horizon, events):
    # Eighths of a full day are four slots. The half-booking release
    # can split those intervals at even positions. Keep the tail exact.
    full = horizon - horizon % 32
    pairs = full // 2
    change = [0] * (horizon - pairs + 1)
    if full == horizon:
        for a, b, desks in events:
            change[a >> 1] += desks
            change[b >> 1] -= desks
    else:
        for a, b, desks in events:
            change[a >> 1 if a < full else a - pairs] += desks
            change[b >> 1 if b < full else b - pairs] -= desks
    change.pop()
    levels = accumulate(change)
    counts = Counter(islice(levels, pairs))
    for level in counts:
        counts[level] *= 2
    if full != horizon:
        counts.update(levels)
    return tuple(sorted(counts.items()))


def _weeks(horizon, events):
    # Each project's consecutive ledger entries belong to one workweek.
    # Other projects can revisit the same week in any submission order.
    weeks = defaultdict(dict)
    previous_week = -1
    for a, b, desks in events:
        week = a // 160
        if week != previous_week:
            delta = weeks[week]
            get = delta.get
            previous_week = week
        delta[a] = get(a, 0) + desks
        delta[b] = get(b, 0) - desks

    counts = defaultdict(int)
    for delta in weeks.values():
        load = previous = 0
        for at in sorted(delta):
            if load:
                counts[load] += at - previous
            previous = at
            load += delta[at]
    idle = horizon - sum(counts.values())
    if idle:
        counts[0] = idle
    return tuple(sorted(counts.items()))


def solve(horizon, events):
    if not horizon:
        return ()
    n = len(events)
    if not n:
        return ((0, horizon),)
    if n == 1:
        a, b, desks = events[0]
        # The first entry is always the positive team reservation.
        duration = b - a
        if duration == horizon:
            return ((desks, duration),)
        return ((0, horizon - duration), (desks, duration))
    if horizon <= 2 * n:
        change = [0] * (horizon + 1)
        for a, b, desks in events:
            change[a] += desks
            change[b] -= desks
        change.pop()
        return tuple(sorted(Counter(accumulate(change)).items()))
    if horizon <= 12 * n:
        return _paired(horizon, events)
    return _weeks(horizon, events)

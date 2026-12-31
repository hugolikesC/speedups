"""Minute counts for an intercity coach terminal's passenger hall."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    # Uniformly address the scheduled half-hours, skipping overnight gaps.
    # Time zero is 06:00 on the first day.
    days, extra = divmod(horizon, 1440)
    departures = max(1, days * 32 + min(32, (extra + 29) // 30))
    state = seed % (1 << 64)

    def pick(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) % (1 << 64)
        return (state * bound) >> 64

    events = []
    while len(events) < n:
        day, slot = divmod(pick(departures), 32)
        anchor = 1440 * day + 30 * slot
        peak = 2 <= slot < 6 or 20 <= slot < 24
        feeders = (2 if peak else 1) + pick(3)
        visible = max(1, horizon - anchor)
        for _ in range(feeders):
            # Most coaches unload in the first six minutes. Late coaches
            # can miss one or both connections in this departure bank.
            if visible > 6 and pick(7) == 0:
                arrival = anchor + 6 + pick(min(20, visible - 6))
            else:
                arrival = anchor + pick(min(6, visible))

            passengers = 33 + pick(23) if peak else 20 + pick(28)
            local = passengers * (25 + pick(31)) // 100
            first = (passengers - local) * (35 + pick(31)) // 100
            second = passengers - local - first
            leave = arrival + 2 + pick(5)
            events.append((arrival, min(leave, horizon), local))

            # Three minutes are needed to reach the boarding area.
            for offset, group in ((12, first), (23, second)):
                if len(events) == n:
                    break
                gate = anchor + offset
                if arrival + 3 > gate:
                    gate += 30
                events.append((arrival, min(gate, horizon), group))
            if len(events) == n:
                break

    return horizon, tuple(events)


def direct(horizon, events):
    """Dense difference array for small observation windows."""
    delta = [0] * (horizon + 1)
    for arrival, departure, passengers in events:
        delta[arrival] += passengers
        delta[departure] -= passengers
    delta.pop()
    histogram = Counter(accumulate(delta))
    return tuple(sorted(histogram.items()))

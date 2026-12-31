"""Project desk reservations, visiting reviewers and remote-work releases."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    """Build a booking ledger in submission order on a working-time calendar."""
    if not (0 <= n <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("unsupported ledger size or calendar length")

    mask = (1 << 64) - 1
    state = (0 if seed is None else seed) & mask

    def pick(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * width) >> 64

    def window(start, stop, left, right):
        # Eighths of the available day, rounded outward to whole slots.
        span = stop - start
        return start + span * left // 8, start + (span * right + 7) // 8

    slots = 32
    days = max(1, (horizon + slots - 1) // slots)
    teams = (2, 3, 4, 4, 5, 6, 6, 8, 10, 12)
    reviews = ((1, 3), (2, 4), (3, 6), (4, 6), (4, 7))
    events = []
    while len(events) < n:
        # A project team usually meets midweek. Its reservation can also
        # cover preparation and follow-up days within the same workweek.
        day = pick(days)
        monday = day - day % 5
        available = min(5, days - monday)
        if available >= 3 and pick(4):
            day = monday + 1 + pick(available - 2)
        open_at = day * slots
        close_at = min(open_at + slots, horizon)
        first = max(monday, day - pick(3))
        last = min(monday + available - 1, day + pick(2))
        start, stop = window(open_at, close_at, pick(3), 6 + pick(3))
        if first < day:
            start = first * slots
        if last > day:
            stop = min((last + 1) * slots, horizon)
        desks = teams[pick(len(teams))]
        events.append((start, stop, desks))

        # Visiting reviewers often book the same hours. Some arrive
        # earlier for setup or stay an extra hour to write up decisions.
        left, right = reviews[pick(len(reviews))]
        for _ in range(1 + pick(4)):
            if len(events) == n:
                break
            early = int(pick(5) == 0)
            late = int(pick(4) == 0)
            a, b = window(open_at, close_at, left - early, right + late)
            events.append((a, b, 1 + int(pick(5) == 0)))

        # Only the core team can release desks, at most once and only
        # during its own booking. A partial ledger remains meaningful.
        if len(events) < n and pick(3):
            left, right = ((0, 4), (4, 8), (0, 8))[pick(3)]
            a, b = window(max(start, open_at), min(stop, close_at), left, right)
            events.append((a, b, -(1 + pick(desks))))

    return horizon, tuple(events)


def direct(horizon, events):
    """Count slots by simultaneous desk demand for a small open calendar."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, stop, desks in events:
        changes[start] += desks
        changes[stop] -= desks
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))

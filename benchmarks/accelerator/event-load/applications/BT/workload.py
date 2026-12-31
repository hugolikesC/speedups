"""Aggregate lighting demand for winter practices at outdoor running tracks."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Return exactly n circuit reservations on a common reporting clock."""
    if not n:
        return horizon, ()
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    sessions = (n + 5) // 6
    # Keep at least quarter-hour resolution when a whole day fits.
    days = min(14, sessions, max(1, horizon // 96))
    minutes = 1440 * days
    events = []

    def reserve(start, stop, watts):
        first = start * horizon // minutes
        after = (stop * horizon + minutes - 1) // minutes
        events.append((first, after, watts))

    for session in range(sessions):
        day = session % days
        if day == 0:
            # The next venue has its own installed lamps and bank sizes.
            lamp = rng.choice((250, 300, 350, 400))
            home = lamp * rng.choice((6, 8, 10))
            bend = lamp * rng.choice((3, 4, 5))
            back = lamp * rng.choice((4, 6, 8))
            path = 40 * rng.randrange(4, 13)

        # Most practices take place in the evening, some before sunrise.
        slot = rng.randrange(22, 27) if rng.randrange(4) == 0 else rng.randrange(68, 77)
        start = day * 1440 + slot * 15
        length = rng.choice((60, 75, 90, 90, 105, 120))
        finish = start + length
        if rng.randrange(3) == 0:
            # Sprint groups use the full oval only for the warm-up.
            oval_end = start + rng.choice((15, 20, 25))
        else:
            oval_end = finish - 5
        pause = start + length // 2

        reserve(start - 15, finish + 15, path)
        reserve(start - 5, finish + 5, home)
        reserve(start, oval_end, bend)
        reserve(start, oval_end, bend)
        reserve(start, oval_end, back)
        reserve(pause, pause + rng.choice((5, 10)), -(home // 2))

    # A partial final batch keeps the full-power booking before any dimming.
    del events[n:]
    return horizon, tuple(events)


def direct(horizon, events):
    """Count watts at every tick on a short reporting clock."""
    if not horizon:
        return ()
    if not events:
        return ((0, horizon),)
    changes = [0] * (horizon + 1)
    for start, stop, watts in events:
        changes[start] += watts
        changes[stop] -= watts
    changes.pop()  # The right boundary has no duration.
    return tuple(sorted(Counter(accumulate(changes)).items()))

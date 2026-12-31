"""Reserved headcount across a city's park lawns in wall-clock minutes."""

from collections import Counter
from itertools import accumulate
from random import Random


_DAY = 1440
_WEEK = 7 * _DAY

# Earliest and latest start in minutes after 06:00, duration choices,
# and minimum and maximum group size. Keep bands in order of first start.
_FITNESS = (0, 120, (45, 60, 75), 6, 24)
_WEEKDAY = (
    _FITNESS,
    (180, 360, (60, 90, 120), 15, 42),    # School visits
    (540, 660, (60, 90), 10, 26),         # Youth practice
    (690, 750, (60, 90, 120), 12, 36),    # Evening leagues
)
_WEEKEND = (
    _FITNESS,
    (120, 270, (75, 90, 120), 14, 36),    # Club games
    (300, 510, (120, 180, 240), 12, 80),  # Picnic permits
    (540, 660, (90, 120, 180), 18, 60),   # Community groups
)


def generate(seed, n, horizon):
    """Emit permit lines in booking order, starting the clock Monday at 06:00."""
    rng = Random(seed)
    if not horizon:
        return 0, tuple((0, 0, rng.randint(6, 24)) for _ in range(n))

    days = (horizon + _DAY - 1) // _DAY
    events = []
    while len(events) < n:
        day = rng.randrange(days)
        weekend = day % 7 >= 5
        bands = _WEEKEND if weekend else _WEEKDAY
        origin = day * _DAY
        last = horizon - origin - 1
        choices = len(bands)
        while bands[choices - 1][0] > last:
            choices -= 1
        first, latest, lengths, low, high = bands[rng.randrange(choices)]
        # Minute precision for a window shorter than one booking slot.
        step = 1 if last < 15 else 15
        start = origin + rng.randrange(first, min(latest, last) + 1, step)
        length = rng.choice(lengths)
        places = rng.randint(low, high)
        meetings = 1 if weekend else rng.randint(1, 6)

        for _ in range(meetings):
            if start >= horizon or len(events) == n:
                break
            end = min(horizon, start + length)
            events.append((start, end, places))
            if len(events) == n:
                break
            # At most one amendment per meeting, linked to that permit.
            amendment = rng.randrange(10)
            if amendment == 0:
                events.append((start, end, -places))
            elif amendment == 1:
                events.append((start, end, -rng.randint(1, places // 2)))
            elif amendment <= 3 and start + 15 < end:
                events.append((start + 15, end, rng.randint(1, 8)))
            start += _WEEK
    return horizon, tuple(events)


def direct(horizon, events):
    """Count all minutes in a short reporting window using a difference list."""
    changes = [0] * (horizon + 1)
    for start, end, places in events:
        changes[start] += places
        changes[end] -= places
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))

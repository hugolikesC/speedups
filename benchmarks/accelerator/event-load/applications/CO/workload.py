"""Quarter-hour escalator lighting schedules across a set of stations."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Sample station rosters in dispatch order, each covering up to a week."""
    rng = Random(seed)
    days = max(1, (horizon + 95) // 96)
    events = []
    while len(events) < n:
        run = rng.randint(1, min(days, 7))
        first = rng.randrange(days - run + 1)
        lanes = rng.choice((2, 2, 3, 4, 6))
        strips = lanes * rng.choice((72, 90, 120, 144))
        landings = lanes * rng.choice((24, 32, 40))
        extra = lanes * rng.choice((12, 18, 24))
        daylight = rng.randrange(3) != 0
        close = rng.choice((64, 68, 72))
        lag = rng.randrange(4)
        for day in range(first, first + run):
            # Each service day begins at 6 am. Staff use the landings
            # for a further half hour to one hour after service closes.
            base = 96 * day
            weekend = day % 7 >= 5
            stop = close - 4 if weekend else close
            slots = [(0, stop, strips), (0, stop + rng.randint(2, 4), landings)]
            if daylight:
                # Skylights displace half of the scheduled landing power.
                slots.append((16 + rng.randrange(5), 34 + rng.randrange(5), -(landings // 2)))
            if weekend:
                slots.append((20 + lag, 40 + lag, extra))
            else:
                slots.extend(((4 + lag, 13 + lag, extra), (42 + lag, 54 + lag, extra)))

            for start, end, watts in slots:
                # A zero-length calendar retains empty base shifts.
                if start and base + start >= horizon:
                    continue
                events.append((base + start, min(base + end, horizon), watts))
                if len(events) == n:
                    return horizon, tuple(events)
    return horizon, ()


def direct(horizon, events):
    """Histogram the running watts on a short calendar."""
    changes = [0] * (horizon + 1)
    for a, b, watts in events:
        changes[a] += watts
        changes[b] -= watts
    changes.pop()  # The horizon endpoint is outside the reporting period.
    return tuple(sorted(Counter(accumulate(changes)).items()))

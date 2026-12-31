"""Monitor pairs of rental skates outstanding across a rink's opening hours."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Return a ticket ledger with exactly n issue or adjustment records."""
    rng = Random(seed)
    days = max(1, (n + 359) // 360)
    minutes = 600 * days
    half = minutes // 2
    records = []

    def tick(minute):
        return (minute * horizon + half) // minutes

    while len(records) < n:
        day = rng.randrange(days)
        session = rng.choice((0, 1, 2, 3, 3, 4, 4, 5))
        gate = 600 * day + 15 + 90 * session
        if day % 7 < 5 and session < 2 and rng.randrange(6) == 0:
            pairs = rng.randint(8, 22)
        else:
            pairs = rng.choice((1, 1, 1, 1, 2, 2, 2, 3, 4, 5))

        # Most parties pick up near the gate opening and hand back at
        # the bell. A late handback can overlap the next session's line.
        pickup = gate + (rng.randint(26, 50) if rng.randrange(5) == 0
                         else rng.randint(0, 25))
        returned = gate + 90
        departure = rng.randrange(10)
        if departure < 2:
            returned -= rng.randint(1, 25)
        elif departure == 2:
            returned += rng.randint(1, 15)
        end = tick(returned)
        records.append((tick(pickup), end, pairs))

        # An early partial return reduces the outstanding count only
        # until the original ticket closes. Keep both entries together.
        if len(records) < n and pairs > 1 and rng.randrange(4) == 0:
            early = rng.randint(pickup + 5, returned - 5)
            records.append((tick(early), end, -rng.randint(1, pairs - 1)))
    return horizon, tuple(records)


def direct(horizon, events):
    """Count durations by a dense difference array for small horizons."""
    changes = [0] * (horizon + 1)
    for pickup, returned, pairs in events:
        changes[pickup] += pairs
        changes[returned] -= pairs
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))

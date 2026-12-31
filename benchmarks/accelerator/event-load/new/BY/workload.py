"""Concurrent paid advertising placements across regional broadcast feeds."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Return a reporting window in seconds and exactly n booking records."""
    if n == 0:
        return horizon, ()
    rng = Random(seed)
    window = max(1, horizon)
    lengths = (6, 10, 15, 15, 20, 30, 30, 30, 60)
    records = []
    while True:
        cue = rng.randrange(window)
        for group in range(rng.randint(2, 5)):
            # A network break has nearby local breaks. Even the shortest
            # first spot covers the cue despite the five-second offset.
            if group == 0:
                feeds = rng.randint(20, 48)
                t = cue
            else:
                feeds = rng.randint(3, 12)
                t = cue - rng.randrange(6)
            for slot in range(rng.randint(2, 5)):
                # The lead buyer takes the whole group. Later spots run
                # on a subset, leaving the other feeds for station promos.
                units = feeds if slot == 0 else rng.randrange(1, feeds)
                start = max(0, t)
                stop = min(horizon, t + rng.choice(lengths))
                records.append((start, stop, units))
                if len(records) < n and rng.randrange(12) == 0:
                    withdrawn = rng.randint(1, units)
                    records.append((start, stop, -withdrawn))
                if len(records) == n:
                    return horizon, tuple(records)
                if stop == horizon:
                    break
                t = stop


def direct(horizon, events):
    """Count seconds by current paid placements on a short timeline."""
    changes = [0] * (horizon + 1)
    for start, stop, units in events:
        changes[start] += units
        changes[stop] -= units
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))

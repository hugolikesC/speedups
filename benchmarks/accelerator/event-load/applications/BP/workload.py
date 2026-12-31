"""Time spent at each staging-disk occupancy during archival scanning."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    rng = Random(seed)
    # Items per folder, seconds per capture, nominal MiB per item.
    paper = (32, 140, 4, 1)
    colour = (12, 64, 15, 18)
    prints = (3, 18, 55, 45)
    maps = (1, 6, 220, 320)
    profiles = (paper, paper, paper, colour, colour, prints, maps)

    # Sample sessions directly, even when the archive spans many idle days.
    days = max(1, horizon // 1440)
    width = min(1440, horizon)
    events = []
    while len(events) < n:
        day = 1440 * rng.randrange(days)
        opening = rng.choice((480, 780))
        low, high, seconds, nominal = rng.choice(profiles)
        clock = opening + rng.randrange(21)
        # The initial delay and first folder take at most 49 minutes,
        # so every session contributes at least one completed job.
        for _ in range(min(n - len(events), rng.randint(3, 15))):
            count = rng.randint(low, high)
            clock += rng.randint(2, 7) + (count * seconds + 59) // 60
            if clock > opening + 180:
                break
            # Estimate compressed output plus one MiB for the manifest.
            size = 1 + (count * nominal * rng.randint(85, 115) + 99) // 100

            # Confirmed transfers free whole batches. A review can delay
            # release, while priority work uses the next half-hour pickup
            # after a fifteen-minute check.
            route = rng.randrange(20)
            if route == 0:
                release = 1440 + 720
            elif route < 4:
                release = 1020 if opening == 480 else 1260
            elif route < 6:
                release = ((clock + 15 + 29) // 30) * 30
            else:
                release = opening + 240

            # Compress very short observations using outward rounding.
            start = day + clock * width // 1440
            stop = min(horizon, day + (release * width + 1439) // 1440)
            events.append((start, stop, size))
    return horizon, tuple(events)


def direct(horizon, events):
    """Minute-indexed control for short observations."""
    changes = [0] * (horizon + 1)
    for start, stop, size in events:
        changes[start] += size
        changes[stop] -= size
    changes.pop()
    histogram = Counter(accumulate(changes))
    return tuple(sorted(histogram.items()))

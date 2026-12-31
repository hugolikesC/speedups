"""Available rendering slots minus requested slots for product launches."""

from collections import Counter
from itertools import accumulate


def generate(seed, n, horizon):
    if n == 0:
        return horizon, ()

    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & mask
        return (state * limit) >> 64

    records = []
    launch = 3000 + draw(2000)
    while len(records) < n:
        remaining = n - len(records)
        batch = min(remaining, 40 + draw(81))
        if remaining - batch < 16:
            batch = remaining
        end = len(records) + batch

        # A pool warms up before publication. A second lease comes online
        # after the first wave of traffic on larger releases.
        shutdown = launch + 22000 + draw(4000)
        slots = 4 + 2 * (batch // 32 + draw(3))
        records.append((launch - 1000 - draw(800), shutdown, slots))
        if batch >= 24:
            records.append((launch + 1800 + draw(2500),
                            launch + 12000 + draw(4000), 4 + 2 * draw(5)))

        while len(records) < end:
            wave = draw(10)
            if wave < 2:
                delay = 0
            elif wave < 7:
                delay = draw(3000)
            else:
                delay = 3000 + draw(15000)
            start = launch + delay
            kind = draw(12)
            if kind < 6:
                workers, elapsed = 1, 120 + draw(361)
            elif kind < 10:
                workers, elapsed = 2, 450 + draw(951)
            else:
                workers, elapsed = 4, 1400 + draw(1801)
            records.append((start, start + elapsed, -workers))

        # Some launches share capacity while others follow an idle gap.
        launch += 12000 + draw(6500) if draw(3) else 30000 + draw(8000)

    # Round shared millisecond boundaries identically at every resolution.
    span = shutdown + 1500
    for i, (a, b, slots) in enumerate(records):
        records[i] = (a * horizon // span, b * horizon // span, slots)
    return horizon, tuple(records)


def direct(horizon, events):
    delta = [0] * (horizon + 1)
    for start, stop, slots in events:
        delta[start] += slots
        delta[stop] -= slots
    delta.pop()
    return tuple(sorted(Counter(accumulate(delta)).items()))

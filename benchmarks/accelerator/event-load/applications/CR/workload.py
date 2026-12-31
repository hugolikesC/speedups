"""Reserved electrical load from apartment laundry bookings."""

from collections import Counter
from itertools import accumulate, islice
from random import Random


def _station(day, rng):
    """One washer and its paired dryer on a given day, in five-minute slots."""
    waves = []
    if day >= 5:
        waves.append((rng.randint(96, 120), rng.randint(2, 4)))
    elif rng.randrange(3) == 0:
        waves.append((rng.randint(84, 102), rng.randint(1, 2)))
    waves.append((rng.randint(192, 210), rng.randint(2, 3)))

    free_dryer = day * 288
    for opening, residents in waves:
        start = day * 288 + opening
        for _ in range(residents):
            length, watts = rng.choice(((7, 450), (9, 950), (9, 950), (12, 1700)))
            stop = start + length
            yield start, stop, watts

            # Some residents line dry. A dryer may still be serving the
            # preceding resident while the next wash is underway.
            if rng.randrange(4):
                transfer = stop + rng.choice((0, 0, 1, 2))
                dry = max(transfer, free_dryer)
                length, watts = rng.choice(((6, 1800), (8, 1800), (10, 2400), (12, 2400)))
                free_dryer = dry + length
                yield dry, free_dryer, watts
            start = stop + rng.randrange(3)


def _bookings(rng):
    # Each building contributes one week from a room with three pairs.
    while True:
        first_day = rng.randrange(7)
        for offset in range(7):
            day = (first_day + offset) % 7
            for _ in range(3):
                yield from _station(day, rng)


def generate(seed, n, horizon):
    """Take n reservations and map their boundaries to the reporting grid."""
    # Count tick midpoints strictly before each boundary in a 2016-slot week.
    def boundary(slot):
        return (slot * horizon + 1007) // 2016

    records = islice(_bookings(Random(seed)), n)
    return horizon, tuple((boundary(a), boundary(b), watts) for a, b, watts in records)


def direct(horizon, events):
    """Accumulate a dense array of wattage changes on short grids only."""
    if not horizon:
        return ()
    delta = [0] * (horizon + 1)
    for start, stop, watts in events:
        delta[start] += watts
        delta[stop] -= watts
    delta.pop()
    return tuple(sorted(Counter(accumulate(delta)).items()))

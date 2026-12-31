"""Greenhouse weather and net electricity readings at 15-minute intervals."""

from itertools import islice, pairwise
from random import Random


def _readings(rng, n, heat, vent):
    phase = rng.randrange(365)
    climate = rng.randrange(90, 171)
    peak_wh = rng.randrange(1000, 3001, 250)
    weather = rng.randrange(-70, 71)
    for index in range(n):
        day, slot = divmod(index, 96)
        if slot == 0:
            season = 90 - abs((phase + day) % 365 - 182)
            weather = (3 * weather + rng.randrange(-70, 71)) // 4
            sunlight = rng.randrange(30, 101)
            mean = climate + season + weather

        # The temperature peaks three hours after solar noon.
        swing = 24 - abs((slot - 12) % 96 - 48)
        outside = mean + 2 * swing + rng.randrange(-3, 4)
        light = max(0, 24 - abs(slot - 48))
        solar = peak_wh * sunlight * light // (100 * 24)
        heating = 18 * max(0, heat - outside)
        fans = 250 if outside >= vent else 0
        yield outside, 90 + heating + fans - solar


def _requests(rng, n, heat, vent):
    bands = (-500, 0, heat, vent, 600)
    while True:
        if rng.randrange(3) == 0:
            # Energy reports partition one calendar block into four bands.
            period = 96 * rng.choice((1, 1, 7, 30))
            start = rng.randrange((n - 1) // period + 1) * period
            stop = min(n, start + period)
            for lo, hi in pairwise(bands):
                yield start, stop, lo, hi
        else:
            # A spot check covers the last few hours at a chosen reading.
            stop = rng.randrange(1, n + 1)
            start = max(0, stop - 4 * rng.choice((2, 6, 12, 24)))
            lo, hi = rng.choice(((-500, 0), (-500, heat), (vent, 600)))
            yield start, stop, lo, hi


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("expected n >= 1 and q >= 0")
    rng = Random(seed)
    heat = rng.randrange(16, 21) * 10
    vent = rng.randrange(24, 30) * 10
    rows = tuple(_readings(rng, n, heat, vent))
    requests = tuple(islice(_requests(rng, n, heat, vent), q))
    return rows, requests

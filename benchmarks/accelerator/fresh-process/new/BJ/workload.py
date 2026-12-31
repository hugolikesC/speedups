"""Ten-minute wind farm readings and energy reports by wind speed."""

from itertools import islice
from random import Random


def _readings(rng, n):
    turbines = rng.randrange(14, 37)
    rated_wh = 500_000 * turbines
    auxiliary_wh = 1_500 * turbines
    wind = rng.randrange(350, 1351)
    remaining = 0
    parked = False
    for _ in range(n):
        if not remaining:
            remaining = rng.randrange(18, 145)
            regime = rng.randrange(16)
            if regime == 0:
                target = rng.randrange(1900, 2701)
            elif regime < 4:
                target = rng.randrange(50, 401)
            else:
                target = rng.randrange(400, 1501)
        remaining -= 1
        # Smooth the wind in cm/s before rounding the sensor to tenths of m/s.
        wind = max(0, (7 * wind + target + 4) // 8 + rng.randrange(-70, 71))
        speed = (wind + 5) // 10
        if speed >= 250:
            parked = True
        elif speed <= 200:
            parked = False

        ramp = min(120, max(30, speed)) ** 3 - 30**3
        efficiency = rng.randrange(945, 986)
        generated = rated_wh * ramp * efficiency // ((120**3 - 30**3) * 1000)
        yield (speed, (0 if parked else generated) - auxiliary_wh)


def _reports(rng, rows):
    bands = (0, 30, 60, 90, 120, 180, 250, 400)
    while True:
        anchor = rng.randrange(len(rows))
        if rng.randrange(4) == 0:
            # Summarize the shift, day, week or four-week period containing the reading.
            duration = rng.choice((48, 144, 144, 1008, 4032))
            start = anchor // duration * duration
            stop = min(start + duration, len(rows))
            for low, high in zip(bands, bands[1:]):
                yield (start, stop, low, high)
        else:
            # Inspect nearby readings exposed to similar wind.
            start = max(0, anchor - rng.randrange(3, 37))
            stop = min(len(rows), anchor + rng.randrange(4, 38))
            speed = rows[anchor][0]
            radius = rng.choice((5, 10, 20))
            yield (start, stop, max(0, speed - radius), speed + radius + 1)


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected positive n and nonnegative q")
    rng = Random(seed)
    rows = tuple(_readings(rng, n))
    return rows, tuple(islice(_reports(rng, rows), q))

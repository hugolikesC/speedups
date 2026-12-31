"""Minute demand readings and short lookback windows for a cold store."""

import random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one reading and a nonnegative request count")

    rng = random.Random(seed)
    start = rng.randrange(1440)
    standby = rng.randrange(180, 281, 20)
    compressor = conveyor = 0
    cooling_change = rng.randrange(17)
    belt_change = 0
    readings = []

    for i in range(n):
        minute = (start + i) % 1440
        staffed = 8 * 60 <= minute < 18 * 60
        if i == cooling_change:
            compressor = 0 if compressor else 1500
            cooling_change = i + (rng.randrange(4, 10) if compressor else rng.randrange(8, 18))
        if not staffed:
            conveyor = 0
        elif i >= belt_change:
            conveyor = 0 if conveyor else 900
            belt_change = i + (rng.randrange(2, 7) if conveyor else rng.randrange(4, 16))

        lights = 300 if staffed else 0
        readings.append(standby + compressor + conveyor + lights)

    requests = []
    for _ in range(q):
        end = rng.randrange(n + 1)
        span = rng.choice((1, 5, 5, 15))
        requests.append((max(0, end - span), end))
    return tuple(readings), tuple(requests)

"""One-second wind components and wide trailing windows for an archive viewer."""

from random import Random


def _readings(rng, n):
    readings = []
    level = rng.randrange(-800, 801)
    eddy = gust = 0
    direction = 1
    while len(readings) < n:
        span = rng.randrange(300, 1201)
        target = rng.randrange(-800, 801)
        change = target - level
        for second in range(min(span, n - len(readings))):
            base = level + (change * second + span // 2) // span
            eddy = (3 * eddy + rng.randrange(-220, 221) + 2) // 4
            if rng.randrange(150) == 0:
                gust = rng.randrange(180, 651)
                direction = -1 if base + eddy < 0 else 1
            readings.append(base + eddy + direction * gust)
            gust = 7 * gust // 8
        level = target
    return tuple(readings)


def generate(seed, n, q):
    rng = Random(seed)
    values = _readings(rng, n)
    shortest = (n + 7) // 8
    longest = n - n // 4
    requests = []
    for _ in range(q):
        width = rng.randrange(shortest, longest + 1)
        stop = rng.randrange(width, n + 1)
        requests.append((stop - width, stop))
    return values, tuple(requests)

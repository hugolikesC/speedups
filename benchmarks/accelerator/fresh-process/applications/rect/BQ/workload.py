"""Compare two rain gauges across time windows and reference rainfall bands."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected a positive reading count and nonnegative query count")
    rng = Random(seed)
    rows = []
    # Both gauges tip every 200 micrometres. Keep the second remainder
    # in hundredths of a micrometre to apply the percentage without rounding.
    reference = rng.randrange(200)
    nearby = rng.randrange(20000)
    wet = rng.randrange(2)
    while len(rows) < n:
        if wet:
            duration = rng.randint(4, 48)
            center = rng.choice((80, 160, 320, 640, 1000, 1800, 3000, 4800))
            spread = center // 4
            capture = rng.randint(95, 105)
            for _ in range(min(duration, n - len(rows))):
                depth = center + rng.randint(-spread, spread)
                tips, reference = divmod(reference + depth, 200)
                other, nearby = divmod(nearby + depth * capture, 20000)
                rows.append((tips, other - tips))
        else:
            duration = rng.randint(8, 96)
            rows.extend([(0, 0)] * min(duration, n - len(rows)))
        wet = not wet

    bands = ((0, 1), (1, 4), (4, 10), (10, 20), (20, 31), (1, 31))
    requests = []
    for _ in range(q):
        horizon = rng.choice((8, 96, 672, 2880, n))
        length = rng.randrange(min(n, horizon) + 1)
        start = rng.randrange(n - length + 1)
        if rng.randrange(4):
            lo, hi = rng.choice(bands)
        else:
            target = rng.randrange(31)
            margin = rng.randint(1, 5)
            lo, hi = target - margin, target + margin + 1
        # The two filter handles can cross or coincide.
        edit = rng.randrange(32)
        if edit == 0:
            lo, hi = hi, lo
        elif edit == 1:
            hi = lo
        requests.append((start, start + length, lo, hi))
    return tuple(rows), tuple(requests)

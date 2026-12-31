"""Inspection windows for moulded spacer thickness deviations in micrometres."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("n must be positive and q nonnegative")
    rng = Random(seed)
    cavities = rng.choice((4, 6, 8, 12))
    offsets = tuple(rng.randint(-8, 8) for _ in range(cavities))
    tray = cavities * rng.choice((6, 8, 10, 12))

    values, lots, alerts = [], [], []
    next_lot = 0
    for shot in range(0, n, cavities):
        if shot == next_lot:
            next_lot = min(n, shot + tray * rng.randint(4, 10))
            lots.append((shot, next_lot))
            material = rng.randint(-12, 12)
            settling = rng.randint(10, 20)
        common = material + settling + rng.randint(-3, 3)
        settling = max(0, settling - 3)
        for offset in offsets[:n - shot]:
            deviation = common + offset + rng.randint(-2, 2)
            values.append(deviation)
            if abs(deviation) > 20:
                alerts.append(shot)  # One incident per rejected part.

    requests = []
    for _ in range(q):
        review = rng.randrange(10)
        if review < 3:
            left = rng.randrange(0, n, tray)
            right = min(left + tray, n)
        elif review == 3:
            left, right = rng.choice(lots)
        elif review < 7 and alerts:
            shot = rng.choice(alerts)
            left = max(0, shot - cavities * rng.randint(0, 4))
            right = min(n, shot + cavities * rng.randint(1, 5))
        elif review == 7:
            left = rng.randrange(n)
            right = left + 1
        else:
            # Two independently selected cursors in the same material lot.
            first, last = rng.choice(lots)
            a, b = rng.randint(first, last), rng.randint(first, last)
            left, right = min(a, b), max(a, b)
        requests.append((left, right))
    return tuple(values), tuple(requests)

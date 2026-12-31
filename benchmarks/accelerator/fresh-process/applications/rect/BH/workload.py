"""Dimensional checks on ordered production lots."""

from random import Random


def generate(seed, n, q):
    if n < 1 or q < 0:
        raise ValueError("Expected at least one part and a nonnegative request count")
    rng = Random(seed)
    rows = []
    while len(rows) < n:
        bias = rng.randint(-10, 10)
        lot = min(n - len(rows), rng.randint(40, 120))
        for _ in range(lot):
            error = bias + rng.randint(-5, 5) + rng.randint(-5, 5)
            if rng.randrange(80) == 0:
                error += rng.choice((-32, 32))
            excess = abs(error) - 8
            rework = 0 if excess <= 0 else rng.randint(5, 10) + 2 * excess
            rows.append((error, rework - 6))

    requests = []
    for number in range(1, q + 1):
        if number % 25 == 0:
            # A broader audit collects all defects on one side of tolerance.
            width = rng.randint((n + 1) // 2, n)
            low, high = rng.choice(((-64, -8), (9, 65)))
        else:
            width = 0 if rng.randrange(32) == 0 else rng.randint(1, min(24, n))
            if rng.randrange(10) == 0:
                # Independently edited histogram bounds can cross.
                low = rng.randint(-20, 20)
                high = rng.randint(-20, 20)
            else:
                low, high = rng.choice(((-16, -8), (-8, 9), (9, 17)))
        left = rng.randint(0, n - width)
        requests.append((left, left + width, low, high))
    return tuple(rows), tuple(requests)

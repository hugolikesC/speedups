"""Timed admissions and visitor counts for a museum gate report."""

from random import Random


def generate(seed, n, q):
    """Return admitted parties in slot order and requests over reporting days."""
    if n < 1 or q < 0:
        raise ValueError("Expected at least one admission and nonnegative request count")

    rng = Random(seed)
    weekday = rng.randrange(7)
    demand = (7, 10, 8, 5, 7, 9, 6, 3, 4, 5, 2)
    rows = []
    boundaries = [0]
    while len(rows) < n:
        # Monday is zero. Friday has three more hours of timed admission.
        hours = 11 if weekday == 4 else 8
        volume = rng.randint(7, 13)
        sizes = (1, 1, 1, 2, 2, 2, 3, 4)
        if weekday >= 5:
            volume += 4
            sizes = (1, 2, 2, 2, 3, 3, 4, 4, 5, 6)
        for slot in range(4 * hours):
            minute = 600 + 15 * slot
            typical = volume * demand[slot // 4] // 8
            parties = rng.randint(max(1, typical // 2), typical + typical // 2)
            for _ in range(min(parties, n - len(rows))):
                if weekday < 5 and minute < 720 and rng.randrange(30) == 0:
                    size = rng.randint(12, 30)
                else:
                    size = rng.choice(sizes)
                rows.append((minute, size))
            if len(rows) == n:
                break
        boundaries.append(len(rows))
        weekday = (weekday + 1) % 7

    days = len(boundaries) - 1
    periods = ((600, 1260), (600, 720), (720, 840), (840, 1080), (1080, 1260))

    def report():
        end = days if rng.randrange(4) == 0 else rng.randint(1, days)
        start = max(0, end - rng.choice((1, 1, 1, 7, 7, 28)))
        if rng.randrange(3) == 0:
            lo = 600 + 15 * rng.randrange(44)
            hi = min(1260, lo + rng.choice((30, 60, 90, 120)))
        else:
            lo, hi = rng.choice(periods)
        return boundaries[start], boundaries[end], lo, hi

    return tuple(rows), tuple(report() for _ in range(q))

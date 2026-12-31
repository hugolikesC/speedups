"""A corridor review of weekday and weekend passenger waits."""

from random import Random


def _interval(rng, weekend):
    # A row represents a departure gap sampled at one stop. Different rows
    # can come from different stops, service patterns and weeks.
    start = rng.randrange(360, 1320)
    if weekend:
        busy = 600 <= start < 990
        scheduled = 10 if busy else 15
        flow = rng.randint(2, 5) if busy else rng.randint(1, 3)
        days = rng.randint(1, 2)
    else:
        busy = 420 <= start < 570 or 960 <= start < 1110
        scheduled = 6 if busy else 10
        flow = rng.randint(4, 9) if busy else rng.randint(1, 4)
        days = rng.randint(1, 5)

    # Departure delays can stretch or compress the gap. Occasionally one
    # trip is missing, leaving an extra scheduled interval between vehicles.
    gap = scheduled + rng.randrange(4) - rng.randrange(4)
    if rng.randrange(24) == 0:
        gap += scheduled
    return start, start + gap, flow, days


def _gap_and_riders(table):
    start, end, flow, days = (("col", table, k) for k in range(4))
    gap = ("-", end, start)
    riders = ("*", gap, ("*", flow, days))
    return gap, riders


def generate(seed, n):
    """Return interval samples and six times the sum of squared wait gaps."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    weekdays = tuple(_interval(rng, False) for _ in range(n))
    weekends = tuple(_interval(rng, True) for _ in range(max(1, 2 * n // 5)))

    a, weekday_riders = _gap_and_riders(0)
    b, weekend_riders = _gap_and_riders(1)
    # For waits uniform on 0 through gap - 1, six times the mean squared
    # difference is 2(a^2 + b^2) - 3ab - 1. The last unit is discrete.
    squares = ("+", ("*", a, a), ("*", b, b))
    cross = ("*", 3, ("*", a, b))
    scaled = ("-", ("-", ("*", 2, squares), cross), 1)
    pairs = ("*", weekday_riders, weekend_riders)
    return (weekdays, weekends), ("*", pairs, scaled)

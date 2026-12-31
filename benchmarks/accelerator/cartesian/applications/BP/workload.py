"""Daily energy scenarios for a machining cell with three part families."""

from random import Random


def _mix(rng):
    pieces = rng.randint(10, 18)
    small = rng.randint(0, pieces)
    medium = rng.randint(0, pieces - small)
    large = pieces - small - medium
    families = sum(1 for count in (small, medium, large) if count)
    return small, medium, large, families


def _cell(rng):
    # Faster settings shorten all cycles but raise the incremental motor load.
    speed = rng.randrange(9)
    small = 20 - speed + rng.randrange(3)
    medium = 28 - speed + rng.randrange(3)
    large = 48 - 2 * speed + rng.randrange(3)
    motor = 2600 + 225 * speed + rng.randint(-100, 100)
    return small, medium, large, motor


def _schedule(rng):
    hours = rng.choice((6, 8, 8, 10, 12))
    shifts = rng.randint(1, min(3, 24 // hours))
    duration = hours * 3600
    # Reserve one startup per shift and enough time for any possible tray.
    capacity = (duration - 120) // (18 * 50 + 3 * 20)
    trays = rng.randint((capacity + 1) // 2, capacity)
    starts = rng.randint(1, shifts)
    return shifts, duration, trays, starts


def _energy():
    a, b, c, families = (("col", 0, k) for k in range(4))
    ta, tb, tc, motor = (("col", 1, k) for k in range(4))
    shifts, seconds, trays, starts = (("col", 2, k) for k in range(4))

    powered = ("*", shifts, seconds)
    baseline = ("+", ("*", 500, powered), ("*", 60, ("-", 86400, powered)))
    cutting = ("+", ("+", ("*", a, ta), ("*", b, tb)), ("*", c, tc))
    # Extra energy above the 500 W base during cutting, setup and startup.
    per_tray = ("+", ("*", motor, cutting), ("*", 20 * 800, families))
    production = ("*", ("*", shifts, trays), per_tray)
    return ("+", ("+", baseline, ("*", 120 * 2500, starts)), production)


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 scenarios per table")
    rng = Random(seed)
    tables = tuple(tuple(draw(rng) for _ in range(n))
                   for draw in (_mix, _cell, _schedule))
    return tables, _energy()

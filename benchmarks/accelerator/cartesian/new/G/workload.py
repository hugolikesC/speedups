"""Net mechanic minutes for bicycle fleet service shifts."""

from random import Random


def _portion(rng, count, low, high):
    """Draw an integer percentage and round its implied count stochastically."""
    return (count * rng.randint(low, high) + rng.randrange(100)) // 100


def _tickets(rng, scenario):
    bikes = rng.randint(42, 78)
    wheels = 2 * bikes
    wear_rate = (9, 16) if scenario == "aging" else (3, 8)
    flat_rate = (6, 10) if scenario == "debris" else (1, 4)
    worn = _portion(rng, wheels, *wear_rate)
    both = _portion(rng, worn, 20, 45)
    flats = both + _portion(rng, wheels - worn, *flat_rate)
    return bikes, flats, worn, both


def _task_minutes(rng):
    # One observation describes the pace of a crew across all four tasks.
    extra = rng.randrange(3)
    inspection = rng.randint(5, 7) + extra
    wheel_setup = rng.randint(6, 9) + extra
    tube_change = rng.randint(3, 6) + extra
    tyre_change = rng.randint(5, 8) + extra
    return inspection, wheel_setup, tube_change, tyre_change


def _roster(rng):
    scheduled = rng.choice((2, 2, 2, 3, 3))
    absent = 1 if rng.randrange(10) == 0 else 0
    minutes = rng.choice((360, 420, 480, 480))
    breaks = 45 if minutes == 480 else 30
    return scheduled, absent, minutes, breaks


def generate(seed, n):
    """Return three independent scenario tables and a signed labour balance."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    scenario = rng.choice(("routine", "aging", "debris"))
    tables = (
        tuple(_tickets(rng, scenario) for _ in range(n)),
        tuple(_task_minutes(rng) for _ in range(n)),
        tuple(_roster(rng) for _ in range(n)),
    )

    bikes, flats, worn, both = (("col", 0, i) for i in range(4))
    inspect, setup, tube, tyre = (("col", 1, i) for i in range(4))
    scheduled, absent, shift, breaks = (("col", 2, i) for i in range(4))

    # A puncture and a worn tyre on the same wheel share one wheel removal.
    removals = ("-", ("+", flats, worn), both)
    handling = ("+", ("*", bikes, inspect), ("*", removals, setup))
    fitting = ("+", ("*", flats, tube), ("*", worn, tyre))
    capacity = ("*", ("-", scheduled, absent), ("-", shift, breaks))
    return tables, ("-", capacity, ("+", handling, fitting))

"""Compare workshop maintenance options for a queue of ready equipment."""

from random import Random


def _job(rng, families, horizon):
    family = rng.randrange(len(families))
    parts, standard_minutes = families[family]
    minutes = standard_minutes + rng.randrange(-10, 11, 5)
    budget = parts + 100 * minutes + 2000 + rng.randrange(-1800, 1801, 100)
    return family, rng.randrange(horizon), minutes, budget


def _technician(rng, horizon):
    slot = rng.randrange(horizon)
    grade = rng.choice((1, 2, 2, 3))
    rate = 35 + grade * 15 + rng.randint(0, 8)
    callout = rng.choice((0, 0, 0, 600, 1200))
    if slot % 4 == 3:
        rate += 20
        callout += 500
    return slot, grade, rate, callout


def _kit(rng, family, list_price):
    price = list_price + rng.randrange(-500, 501, 50)
    if rng.randrange(3) == 0:
        # Returning the old part earns credit but takes extra shop time.
        return family, price, rng.choice((10, 15, 20)), price // 5
    return family, price, rng.choice((0, 0, 5)), 0


def _margin():
    minutes = ("+", ("col", 0, 2), ("col", 3, 2))
    rate = ("+", ("col", 1, 3), ("col", 2, 2))
    fixed = ("+", ("col", 1, 2), ("col", 2, 3))
    net_parts = ("-", ("col", 3, 1), ("col", 3, 3))
    available = ("-", ("col", 0, 3), net_parts)
    return "-", available, ("+", fixed, ("*", minutes, rate))


def generate(seed, n):
    """Return jobs, bay openings, staff offers, kits and the budget query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    families = tuple(
        (rng.randrange(2000, 14001, 100), rng.randrange(40, 81, 5))
        for _ in range((n + 11) // 12)
    )
    bays = tuple(
        (rng.randrange(400, 1201, 50), rng.randint(10, 22))
        for _ in range(rng.randint(3, 8))
    )
    horizon = (n + len(bays) - 1) // len(bays)
    jobs = tuple(_job(rng, families, horizon) for _ in range(n))
    openings = tuple(
        (i // len(bays), i % len(bays), *bays[i % len(bays)]) for i in range(n)
    )
    staff = tuple(_technician(rng, horizon) for _ in range((3 * n + 3) // 4))
    # Stock each family before allocating the remaining kits.
    stock = []
    for i in range((n + 3) // 4):
        family = i if i < len(families) else rng.randrange(len(families))
        stock.append(_kit(rng, family, families[family][0]))
    tables = jobs, openings, staff, tuple(stock)
    edges = ((0, 1, ">=", 0), (1, 0, "==", 0), (0, 0, "==", 0))
    return tables, edges, 0, _margin()

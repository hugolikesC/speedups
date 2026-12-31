"""Factory cartons, collection cutoffs and connecting freight quotes."""

from random import Random


def _carton(rng):
    line = rng.randrange(4)
    kilograms = rng.randint(1, (3, 6, 15, 24)[line])
    packed = 360 + 5 * rng.randrange(157)
    allowance = 850 + 35 * kilograms + 25 * rng.randint(-4, 8)
    return line + 1, packed, kilograms, allowance


def _shuttle(rng, cutoff):
    ready = cutoff + 5 * rng.randint(10, 22)
    return cutoff, ready, 5 * rng.randint(8, 19), rng.randint(3, 8)


def _departure(rng, run, cutoff):
    delivered = cutoff + 5 * rng.randint(24, 72)
    return cutoff, run, delivered, 5 * rng.randint(4, 16)


def _offers(rng, departures):
    for cutoff, run, delivered, _ in departures:
        premium = 60 if delivered - cutoff <= 180 else 0
        for _ in range(rng.randint(1, 3)):
            booking = premium + 5 * rng.randint(25, 50)
            rate = rng.randint(15, 35)
            credit = rng.choice((0, 0, 0, 25, 50))
            yield run, booking, rate, credit


def _margin():
    packed, mass, allowance = (("col", 0, k) for k in (1, 2, 3))
    pickup, local_rate = ("col", 1, 2), ("col", 1, 3)
    delivered, handling = ("col", 2, 2), ("col", 2, 3)
    booking, trunk_rate, credit = (("col", 3, k) for k in (1, 2, 3))
    fees = ("+", ("+", pickup, handling), ("-", booking, credit))
    freight = ("*", mass, ("+", local_rate, trunk_rate))
    # The factory charges one cent per minute between packing and delivery.
    elapsed = ("-", delivered, packed)
    return "-", allowance, ("+", ("+", fees, freight), elapsed)


def generate(seed, n):
    """Return a day's shipping options grouped by production line."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 to 8192 cartons")
    rng = Random(seed)
    collections = (n + 127) // 128
    runs = (n + 255) // 256
    cartons = tuple(_carton(rng) for _ in range(n))
    # Space the day's collections and departures on a five-minute grid.
    shuttles = tuple(
        _shuttle(rng, 360 + 5 * (156 * i // collections))
        for i in range(1, collections + 1)
    )
    departures = tuple(
        _departure(rng, i, 480 + 5 * (156 * i // runs))
        for i in range(1, runs + 1)
    )
    offers = tuple(_offers(rng, departures))
    edges = ((0, 1, "<=", 0), (1, 1, "<", 0), (2, 1, "==", 0))
    return (cartons, shuttles, departures, offers), edges, 0, _margin()

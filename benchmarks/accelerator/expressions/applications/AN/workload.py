"""Compare unlit tennis clinic options across a four-week planning period."""

from random import Random


def _windows(rng, parks, n):
    first_weekday = rng.randrange(7)
    first_sunset = rng.randrange(1050, 1190, 5)
    drift = rng.choice((-2, -1, 1, 2))
    for i in range(n):
        day, site = divmod(i, len(parks))
        start, shade, _ = parks[site]
        weekday = (first_weekday + day) % 7
        weekend = weekday >= 5
        opening = start - 45 if weekend else start
        # A local obstruction shortens usable daylight. Leave ten minutes
        # for closing and publish only whole five-minute increments.
        cutoff = first_sunset + day * drift - shade - 10
        minutes = 5 * (max(0, cutoff - opening) // 5)
        surcharge = rng.choice((100, 150, 200)) if weekend else 0
        yield site, weekday, minutes, surcharge


def _courts(rng, parks, count):
    for court in range(count):
        site = court if court < len(parks) else rng.randrange(len(parks))
        rate = parks[site][2] + rng.randrange(-2, 4)
        fixed = rng.choice((0, 75, 100, 150))
        yield court, site, rate, fixed


def _clinics(rng, count):
    for _ in range(count):
        minutes = rng.choice((30, 45, 60, 60, 75, 90, 120))
        players = rng.choice((2, 3, 4, 4, 5, 6))
        price = 200 + minutes * rng.choice((12, 15, 18, 20))
        discount = rng.choice((0, 0, 0, 150, 250))
        yield minutes, players, price, discount


def _coaches(rng, count):
    for coach in range(count):
        capacity = rng.choice((2, 3, 4, 4, 5, 6, 6))
        rate = rng.randrange(32, 55) + 3 * capacity
        prep = rng.choice((5, 10, 15))
        yield coach, capacity, rate, prep


def generate(seed, n):
    """Return park evenings, courts, clinic proposals, coach quotes and query."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected an integer n from 1 through 8192")
    rng = Random(seed)
    # Each park has a weekday start time, lost daylight and a base court rate.
    parks = tuple(
        (rng.randrange(975, 1040, 5), rng.randrange(0, 35, 5), rng.randrange(14, 31))
        for _ in range((n + 27) // 28)
    )
    tables = (
        tuple(_windows(rng, parks, n)),
        tuple(_courts(rng, parks, (n + 6) // 7)),
        tuple(_clinics(rng, (n + 2) // 3)),
        tuple(_coaches(rng, (n + 31) // 32)),
    )
    edges = ((0, 0, "==", 1), (0, 2, ">=", 0), (2, 1, "<=", 1))

    minutes, players, price, discount = (("col", 2, i) for i in range(4))
    receipts = ("*", players, ("-", price, discount))
    rental = ("+", ("col", 1, 3), ("*", minutes, ("col", 1, 2)))
    coaching = ("*", ("col", 3, 2), ("+", minutes, ("col", 3, 3)))
    costs = ("+", ("col", 0, 3), ("+", rental, coaching))
    return tables, edges, 1, ("-", receipts, costs)

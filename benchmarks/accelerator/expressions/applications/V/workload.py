"""Catering quotes for buying a sealed case of chilled sauce portions."""

from random import Random


def _savings():
    # Each alternative supplies a single booking. Its usual supplier charges
    # a delivered price per portion, with no obligation to buy spare portions.
    day, meals, usual = ("col", 0, 1), ("col", 0, 2), ("col", 0, 3)
    price, storage = ("col", 1, 2), ("col", 1, 3)
    size, packing, waste = ("col", 2, 0), ("col", 2, 2), ("col", 2, 3)
    distance, rate, loading = ("col", 3, 0), ("col", 3, 2), ("col", 3, 3)
    purchase = ("+", ("*", size, price), packing)
    holding = ("*", day, storage)
    surplus = ("*", ("-", size, meals), waste)
    delivery = ("+", ("*", distance, rate), loading)
    cost = ("+", ("+", purchase, holding), ("+", surplus, delivery))
    return "-", ("*", meals, usual), cost


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("expected 1 through 8192 bookings")
    rng = Random(seed)
    bookings, routes = [], []
    for booking in range(n):
        # Day zero is the purchase date. More functions fall late in the week.
        day = 7 * rng.randrange(3) + rng.choice((0, 1, 2, 3, 4, 4, 5, 5, 6))
        meals = rng.randint(40, 64)
        bookings.append((booking, day, meals, rng.randint(65, 95)))
        # Approved routes vary in mileage and the carrier's tariff.
        distance = rng.randint(4, 24)
        routes.append((distance, booking, rng.randint(22, 45), rng.randint(60, 240)))
        if rng.randrange(3) == 0:
            routes.append((distance + rng.randint(1, 6), booking,
                           rng.randint(15, 33), rng.randint(40, 180)))

    lots, cases = [], []
    for lot in range((n + 1) // 2):
        last_day = rng.randrange(25)
        # Lots with less remaining shelf life tend to cost less per portion.
        price = rng.randint(25, 37) + last_day // 2
        lots.append((lot, last_day, price, rng.randint(5, 13)))
        # Even the smallest case covers the largest booking.
        sizes = (64, 72, 80, 96)
        start = rng.randrange(3)
        for size in sizes[start:start + rng.randint(1, 2)]:
            cases.append((size, lot, rng.randint(20, 100), rng.randint(1, 5)))

    tables = tuple(map(tuple, (bookings, lots, cases, routes)))
    edges = ((0, 1, "<=", 1), (1, 0, "==", 1), (0, 0, "==", 1))
    return tables, edges, 1, _savings()

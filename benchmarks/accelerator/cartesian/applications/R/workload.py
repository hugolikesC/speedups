"""Forecast tour margins across passenger mixes and proposed fare cards."""

from random import Random


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected a departure count from 1 to 8192")
    rng = Random(seed)

    # Vehicle capacity, seats withheld, per-rider cost and fixed trip cost.
    departures = []
    for _ in range(n):
        capacity = rng.choice((16, 24, 32, 48, 56))
        withheld = rng.randint(0, capacity // 8)
        rider = 25 * rng.randint(9, 26)
        fixed = 100 * rng.randint(110, 200) + capacity * rng.randint(400, 800)
        departures.append((capacity, withheld, rider, fixed))

    # Cohorts of 100 sales. Family and concession-heavy groups differ.
    mixes = []
    for _ in range((n + 3) // 4):
        profile = rng.randrange(4)
        if profile == 0:
            children, reduced = rng.randint(25, 40), rng.randint(3, 14)
        elif profile == 1:
            children, reduced = rng.randint(0, 6), rng.randint(32, 52)
        else:
            children, reduced = rng.randint(6, 18), rng.randint(10, 26)
        passes = rng.randint(0, 15)
        mixes.append((100 - children - reduced - passes, children, reduced, passes))

    # Corresponding cents collected, including a pass issuer's reimbursement.
    cards = []
    for _ in range((n + 15) // 16):
        base = rng.randint(18, 46)
        child = base * rng.choice((40, 50, 60))
        reduced = base * rng.choice((65, 75, 80))
        passes = 100 * rng.randint(0, base // 4)
        cards.append((100 * base, child, reduced, passes))

    capacity, withheld, rider, fixed = (("col", 0, k) for k in range(4))
    receipts = [("*", ("col", 1, k), ("col", 2, k)) for k in range(4)]
    gross = ("+", ("+", receipts[0], receipts[1]), ("+", receipts[2], receipts[3]))
    margin = ("-", gross, ("*", 100, rider))
    expr = ("-", ("*", ("-", capacity, withheld), margin), ("*", 100, fixed))
    return (tuple(departures), tuple(mixes), tuple(cards)), expr

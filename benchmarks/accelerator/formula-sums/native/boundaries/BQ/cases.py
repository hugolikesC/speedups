"""Storage contracts that switch between credits and charges at a deadline.

Prices are in cents. A daily credit can become a fee or the reverse.
Flat rates make the day of the switch visible. Larger synthetic tariffs
stress cancellation when a single day's price can dwarf the final balance.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    rate = rng.randint(25, 250)
    credit = (-rate, 0, 0, 0)
    debit = (rate, 0, 0, 0)
    small = rng.randint(51, 119)
    large = rng.randrange(10**12, 5 * 10**14)

    # The daily change in x**4 gives a cubic price. The credit uses a
    # fifteenfold rate so that the two halves of an even contract balance.
    u = rng.randint(1, 2000)
    fees = (u, 4 * u, 6 * u, 4 * u)
    credits = tuple(-15 * c for c in fees)

    # For an odd length, start the same tariff one unit further along.
    # Reduce both daily magnitudes by a fixed allowance, down to a minimum
    # first-day fee of one cent.
    allowance = 15 * u - 1
    odd_fees = (15 * u - allowance, 28 * u, 18 * u, 4 * u)
    odd_credits = (allowance - 225 * u, -420 * u, -270 * u, -60 * u)

    yield 0, (0, 1, 0), "<=", credit, debit
    yield 1, (0, -1, 0), "!=", debit, credit
    for op in ("<", "<=", "==", "!=", ">=", ">"):
        # Last day, between two days and exactly on a middle day.
        yield 2, (-1, 1, 0), op, credit, debit
        yield 2 * small, (1 - 2 * small, 2, 0), op, debit, credit
        yield 2 * small + 1, (small, -1, 0), op, credit, debit

        # Mirror (100 - x)**3 against (x + 1)**3 in both directions.
        yield 100, (-50, 1, 0), op, (-1000000, 30000, -300, 1), (1, 3, 3, 1)
        yield 100, (50, -1, 0), op, (1000000, -30000, 300, -1), (-1, -3, -3, -1)

        # Multiplying the deadline test by x + 1 adds no switch on valid days.
        for k, shifts in ((small, (0,)), (large, (-1, 0, 1))):
            for delta in shifts:
                # At a large k, a shift this small can disappear in floating point.
                yield 2 * k, (delta - k, 1 - k, 1), op, credits, fees
                yield 2 * k + 1, (k - delta, k - 1, -1), op, odd_credits, odd_fees

        # A single closing invoice can offset a long run of daily credits.
        yield 2 * large + 1, (-2 * large, 1, 0), op, (-1, 0, 0, 0), (1, 1, 0, 0)

        # Exercise the maximum duration and the signed coefficient limits.
        yield 10**15, (-2 * 10**15, 4, 0), op, (-10**6, 0, 0, 0), (10**6, 0, 0, 0)
        yield 10**15, (2 * 10**15, -4, 0), op, (10**6, 0, 0, 0), (-10**6, 0, 0, 0)

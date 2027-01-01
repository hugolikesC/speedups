"""Storage tariffs with a billing period and a compensating credit period.

Daily prices in cents follow the increase in a cumulative usage allowance.
A change of rate can move a whole day from charges to credits. Other plans
issue a single settlement credit with a one-cent adjustment. Large scales
stress cancellation when the two sides of the ledger nearly balance.
"""

from random import Random


# Coefficients of (x + 1)**k - x**k in increasing powers of the day.
DAILY = (
    (1, 0, 0, 0),
    (1, 2, 0, 0),
    (1, 3, 3, 0),
    (1, 4, 6, 4),
)


def _rate(k, cents):
    return tuple(cents * coefficient for coefficient in DAILY[k - 1])


def cases(seed):
    # Give positive and negative integer seeds separate streams.
    rng = Random(2 * seed if seed >= 0 else -2 * seed - 1)
    yield 0, (0, 1, 0), "<=", _rate(1, 1), _rate(1, -1)
    yield 1, (0, -1, 0), ">", _rate(1, -1), _rate(1, 1)
    midpoints = (
        1, 2, rng.randint(3, 60), 125,
        rng.randint(200, 20000), 999999,
        500_000_000_000, 500_000_000_001, 10**12, 10**13,
        rng.randint(10**14, 4 * 10**14), 5 * 10**14,
    )
    for i, h in enumerate(midpoints):
        n = 2 * h
        k = 1 + i % 4
        # At twice the duration the usage allowance grows by a factor of 2**k.
        ratio = 2**k - 1
        ceiling = 10**6 // (ratio * max(DAILY[k - 1]))
        unit = ceiling if i % 3 == 0 else rng.randint(ceiling // 2, ceiling)
        debit = _rate(k, ratio * unit)
        credit = _rate(k, -unit)

        # Switch on day h, one day late, between days, or one day early.
        yield n, (-h, 1, 0), "<", debit, credit
        yield n, (-h, 1 - h, 1), "<=", debit, credit
        yield n, (2 * h - 1, -2, 0), ">", debit, credit
        yield n, (2 - 2 * h, 3 - h, 1), ">=", credit, debit

        # A settlement on day h credits the allowance for the whole term.
        k = 1 + i % 3
        unit = 10**6 // (2**k)
        regular = _rate(k, unit)
        settlement = list(regular)
        settlement[k] -= unit * 2**k
        settlement[0] += 1
        yield n, (-h, 1, 0), "==", tuple(settlement), regular
        settlement[0] -= 2
        yield n, (h, h - 1, -1), "!=", regular, tuple(settlement)

    # A holiday credit covers the middle third. Move both boundaries
    # from half days to whole days, then change which side owns the ties.
    for h in (2, 41, rng.randint(1000, 100000), 15_000_000):
        # The middle third uses 15 units for every 66 in the outer thirds.
        unit = rng.randint(1800, 2525)
        debit = _rate(4, 15 * unit)
        credit = _rate(4, -66 * unit)
        between = ((1 - 2 * h) * (1 - 4 * h), 4 - 12 * h, 4)
        yield 3 * h, between, "<", credit, debit
        yield 3 * h, (2 * h * h, -3 * h, 1), "<", credit, debit
        yield 3 * h, (-2 * h * h, 3 * h, -1), ">=", credit, debit

"""One-day surcharges and rebates on an otherwise free rental contract.

The trigger can be a narrow dip in a daily score, a scheduled inspection,
or the last rental day. Large odd coefficients deliberately magnify the
cost of charging a neighboring day or overlooking a tie. Prices are in
synthetic billing units, with negative prices representing credits.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    free = (0, 0, 0, 0)
    bound = 2 * 10**15
    lengths = (
        1, 2, 7, 31, 120, 250,
        10**12, 10**12 + 1, 7 * 10**13 + 9, 10**14, 10**15 - 1, 10**15,
    )
    for index, n in enumerate(lengths):
        sign = 1 if index % 2 == 0 else -1
        price = (sign * 999999, -sign * rng.randrange(900001, 999999, 2),
                 sign * rng.randrange(900001, 999999, 2), sign * 999999)

        # In coordinates t = day - center, the score is a*t*t + tilt*t.
        # One neighbor scores just two units more than the center.
        center = rng.randrange(1, min(n, 16000000), 2) if n > 1 else 0
        a = (bound // (center + 1)**2 - 1) | 1
        tilt = sign * (a - 2)
        b = tilt - 2 * a * center
        c = center * (a * center - tilt)
        yield n, (c - 1, b, a), "<", price, free
        yield n, (c, b, a), "<=", price, free
        yield n, (1 - c, -b, -a), ">", price, free
        yield n, (-c, -b, -a), ">=", price, free

        # An exact inspection date can lie far beyond the early score dip.
        visit = rng.randrange((n // 2) | 1, n, 2) if n > 1 else 0
        slope = (bound // max(1, visit) - 1) | 1
        yield n, (-slope * visit, slope, 0), "==", price, free
        yield n, (slope * visit, -slope, 0), "!=", free, price

        # The final day changes branches at a half-day or an exact tie.
        yield n, (3 - 2 * n, 2, 0), "<=", free, price
        yield n, (1 - n, 1, 0), "<", free, price

"""Daily depot tariffs that switch when forecast load meets a capacity rule.

Prices are in cents. A negative price represents a service credit. Short
contracts include a normal busy spell between two capacity crossings.
The extreme coefficients and long horizons deliberately stretch the same
rules until individual products exceed 64 bits, even at some exact ties.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    horizon = 10**15
    bound = 2 * horizon
    cap = 10**6
    regular = (rng.randint(50, 120), 2, 0, 0)
    extra = (regular[0] + 20, 4, 1, 0)
    debit = (cap, cap - 1, -cap, cap)
    credit = (-cap, cap, 1 - cap, -cap)
    ops = ("<", "<=", "==", "!=", ">=", ">")

    # Short contracts include empty and clipped intervals.
    for n, op in enumerate(ops):
        yield n, (0, 2, -1), op, extra, regular

    def variants(n, guard, yes, no):
        for op in ops:
            yield n, guard, op, yes, no

    start = rng.randint(8, 40)
    end = rng.randint(90, 160)
    yield from variants(180, (-start * end, start + end, -1), extra, regular)

    # Even short runs can exceed 64 bits. The second discriminant is 1
    # despite subtracting two products of about 4 * 10**30.
    yield from variants(250, (0, -bound, bound), extra, regular)
    yield from variants(249, (horizon, 1 - bound, horizon - 1), debit, credit)

    # The square at the second crossing is exactly 2**64.
    edge = 2**32
    yield from variants(edge + 2, (edge, -edge - 1, 1), debit, regular)

    # Wrapping to 64 bits would create false ties on both sides of the
    # second crossing, including the final day at twice its index.
    turn = 2**47
    yield from variants(2 * turn + 1, (0, -turn, 1), credit, debit)

    # Steep excursions in both the quadratic and the linear case.
    yield from variants(horizon, (bound, 0, -bound), credit, debit)
    crossing = rng.randint(10**7, 9 * 10**7)
    yield from variants(horizon, (crossing * 10**7, -(10**7), 0), debit, extra)

    # At the interior switch, two huge products cancel to within one unit.
    pivot = rng.randint(horizon // 3, 2 * horizon // 3)
    for offset in (-1, 0, 1):
        yield from variants(horizon, (offset, -2 * pivot, 2), debit, credit)

    # Place a distant root on the last billed day, then just beyond it.
    yield from variants(horizon, (1 - horizon, horizon, -1), credit, regular)
    yield from variants(horizon, (bound, -horizon - 2, 1), extra, debit)

    # A shallow minimum can produce two ties, a single tie or none.
    day = rng.randint(30_000_000, 44_000_000)
    length = rng.randint(10**12, horizon - 1)
    for offset in (-1, 0, 1):
        yield from variants(length, (day * day + offset, -2 * day, 1), extra, credit)

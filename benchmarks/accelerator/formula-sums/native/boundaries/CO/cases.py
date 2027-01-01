"""Rental tariffs with a brief discount or credit when demand crosses a limit.

The prices deliberately use extreme coefficients. A single eligible day
can reverse a large charge or reduce it by just one unit. Short bookings
test the first few days, while long ones place a narrow change far from
the start or immediately before the booking ends.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    limit = 2 * 10**15
    maximum = 10**6
    rate = (maximum,) * 4
    credit = (-maximum,) * 4
    discount = (maximum - 1, maximum, maximum, maximum)

    short = rng.randint(8, 250)
    turn = rng.randint(2, short - 3)
    scale = (limit - 1) // (turn * (turn + 1))
    long = rng.randint(10**12, 10**15)
    peak = rng.randint(41_000_000, 44_000_000)
    end = 10**15

    for op in ("<", "<=", "==", "!=", ">=", ">"):
        # Zero to three charged days, with exact ties on days zero or one.
        yield 0, (limit, -limit, limit), op, credit, rate
        yield 1, (0, limit, -limit), op, discount, rate
        yield 2, (-limit, limit, 0), op, credit, rate
        yield 3, (0, -limit, limit), op, rate, credit

        for shift in (-1, 0, 1):
            # Shift the minimum on day one by a single unit either way.
            guard = (limit // 2 + shift, -limit, limit // 2)
            yield 4, guard, op, credit, rate

            # Consecutive roots leave no whole day strictly between them.
            guard = (scale * turn * (turn + 1) + shift, -scale * (2 * turn + 1), scale)
            yield short, guard, op, discount, rate

            # A distant peak touches the limit on one day before shifting.
            guard = (shift - peak * peak, 2 * peak, -1)
            yield long, guard, op, credit, rate

            # The last day lies on the line or half a day from its crossing.
            guard = (shift - 2 * (end - 1), 2, 0)
            yield end, guard, op, discount if shift == 0 else credit, rate

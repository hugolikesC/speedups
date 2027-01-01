"""Daily storage fees with free days on one side of a billing rule.

The signed price starts near one currency unit and changes by just one
millionth of a unit per day. Negative amounts are credits. The extended
schedules stress exact totals when a single billed day can matter.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    unit = 10**6
    fee = rng.randint(910000, unit - 1)
    review = rng.randint(12, 39)
    renewal = rng.randint(10**12, 10**14)
    last = 10**15 - 1
    # The largest whole day whose square fits the guard coefficient limit.
    peak = 44_721_359

    schedules = (
        # Empty, singleton and short accounts. Test an exact cutoff and
        # the half-day immediately after the review.
        (0, (0, 1, 0), unit, 1),
        (1, (0, -1, 0), -unit, -1),
        (2, (1, -1, 0), unit, -1),
        (80, (-review, 1, 0), fee, 1),
        (80, (2 * review + 1, -2, 0), fee, -1),
        # A single touch and two consecutive days tied at the boundary.
        (120, (review**2, -2 * review, 1), -fee, 1),
        (250, (review * (review + 1), -2 * review - 1, 1), unit, -1),

        # When the fee changes sign, billing one extra day can add or
        # remove just one unit of the smallest denomination.
        (2 * fee + 1, (1 - fee, 1, 0), fee, -1),
        (2 * fee + 1, (-1 - fee, 1, 0), -fee, 1),

        # Long accounts with an isolated tie or a short billed interval.
        (10**12, (peak**2, -2 * peak, 1), fee, 1),
        (10**12 + 1, (1 - peak**2, 2 * peak, -1), -fee, -1),
        (3 * renewal, (renewal, -renewal - 1, 1), unit, 1),

        # Extreme guard constants and switches at or just before the last day.
        (10**15, (-2 * 10**15, 4, 0), -unit, -1),
        (10**15, (2 * 10**15, -3, 0), fee, 1),
        (10**15, (-last, 1, 0), -fee, -1),
        (10**15, (2 * last - 1, -2, 0), unit, 1),
    )
    free = (0, 0, 0, 0)
    for index, (n, guard, initial, change) in enumerate(schedules):
        price = (initial, change, 0, 0)
        yes, no = (price, free) if index % 2 else (free, price)
        for comparison in ("<", "<=", "==", "!=", ">=", ">"):
            yield n, guard, comparison, yes, no

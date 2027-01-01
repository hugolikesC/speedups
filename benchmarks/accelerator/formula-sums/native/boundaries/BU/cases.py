"""Daily storage charges switch when a depot's forecast crosses a target.

The forecast peaks or bottoms out halfway between two daily readings.
Those days tie even when the continuous curve crosses the target between
them. A flat rate and a surcharge in cents test which days get billed.
Long horizons use deliberately extreme fees and credits to stress arithmetic.
"""

from random import Random


def _forecast(day, radius, scale, offset):
    # At zero offset the target is met on two days symmetric about day + 1/2.
    left = day - radius
    right = day + 1 + radius
    return scale * left * right + offset, -scale * (left + right), scale


def cases(seed):
    rng = Random(seed)
    day = rng.randint(12, 118)
    radius = rng.randint(1, day - 2)
    rent = rng.randint(80, 240)
    extra = rng.randint(5, 45)
    flat = (rent, 0, 0, 0)
    # The surcharge also turns between days and is positive on every day.
    raised = (rent + extra + day * (day + 1), -2 * day - 1, 1, 0)

    end = 10**15
    span = rng.randint(10**12, end)
    inner = rng.randint(10**11, span // 2 - 2)
    half = end // 2
    # Both cubic rates turn at day 1/2 and remain distinct at integer days.
    fee = (10**6, -10**6, 250_000, 10**6)
    credit = (-10**6, 10**6, -250_000, -10**6)
    extended = (
        # Largest d with d * (d + 1) within the constant coefficient bound.
        (span, 44_721_359, 0, 1, 0),
        (span, 15_000_000, 0, -8, -1),
        # Roots at 1 and end - 2, then at 1 and the excluded endpoint.
        (end, half - 1, half - 2, 2, 0),
        (end, half, half - 1, 1, 0),
        (end, end - 1, end - 2, -1, 1),
        (span, inner, inner - 1, -2, -1),
    )

    for i, op in enumerate(("<", "<=", "==", "!=", ">=", ">")):
        yield i, _forecast(-1, 0, 1, 0), op, raised, flat
        yield 5, _forecast(0, 0, -2 * end, 0), op, raised, flat
        # Clip the tied days, or put the second crossing just outside the bill.
        yield day + 1, _forecast(day, 0, -1, 0), op, raised, flat
        yield day + radius + 1, _forecast(day, radius, -3, 0), op, raised, flat
        length = 2 * day + 2
        yield length, _forecast(day, day, -1, 0), op, raised, flat
        # The readings nearest the turn equal the offset. The minimum of
        # the continuous curve is two units lower, exactly zero at offset 2.
        for offset in (-1, 0, 1, 2, 3):
            yield length, _forecast(day, 0, 8, offset), op, raised, flat
        for n, center, width, scale, shift in extended:
            yield n, _forecast(center, width, scale, shift), op, fee, credit

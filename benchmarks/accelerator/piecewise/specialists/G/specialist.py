"""Kiln energy totals from the overlap of two batch intervals."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, chamber, product = expr
    _, shelves, rate = product

    # A full load requires (2*x - span)^2 <= span^2 - threshold.
    span = shelves[3] // 4
    radius = isqrt(span * span + shelves[4])
    first = (span - radius + 1) // 2
    full_count = span + 1 - 2 * first

    # Only the batches strictly before the change pay the original rate.
    change = -rate[4]
    early = change - first
    if early < 0:
        early = 0
    elif early > full_count:
        early = full_count

    extra = shelves[5] - shelves[6]
    all_shelves = n * shelves[6] + full_count * extra
    original_shelves = change * shelves[6] + early * extra
    heating = chamber[5] + (n - 1) * chamber[6]
    return heating + all_shelves * rate[6] + original_shelves * (rate[5] - rate[6])

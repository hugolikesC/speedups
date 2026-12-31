"""Exact total for the two-tier dispatch rebate."""

from math import isqrt


def solve(n, expr):
    if n <= 1:
        return 0  # No dispatches are complete on the first morning.

    _, _, growth, slope, neg_upper, enhanced, ordinary = expr
    _, (_, premium, _), activation = enhanced
    standard = ordinary[5][1]

    # The last day strictly below target T has P(day) <= T-1.
    # Its successor is the first morning eligible for the new rate.
    square = slope * slope
    twice = 2 * growth
    four = 4 * growth
    first = 1 + (isqrt(square + four * (-ordinary[4] - 1)) - slope) // twice
    if first >= n:
        return 0
    upgrade = 1 + (isqrt(square + four * (-neg_upper - 1)) - slope) // twice

    # P(x) is the shipment count before day x. A paid interval takes
    # the difference of its endpoints even when both tiers start together.
    unpaid = first * (growth * first + slope)
    total = n * (growth * n + slope)
    if upgrade >= n:
        return standard * (total - unpaid)
    before_upgrade = upgrade * (growth * upgrade + slope)
    return (standard * (before_upgrade - unpaid)
            + premium * (total - before_upgrade) + activation[5])

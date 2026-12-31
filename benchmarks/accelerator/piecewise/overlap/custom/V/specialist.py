"""Exact ferry ticket revenue in whole dollars."""

from math import isqrt


def solve(n, expr):
    # Both generated rules are inclusive monic quadratics with integer
    # endpoints inside the bookings. They obey first < start <= last < end.
    _, riders, fares = expr
    _, _, _, b, c, group, regular = riders
    _, _, _, d, e, peak, base = fares

    # The root gaps give each block's length after adding one.
    group_gap = isqrt(b*b - 4*c)
    peak_gap = isqrt(d*d - 4*e)
    # Twice the last group index is group_gap - b. Twice the first
    # peak index is -d - peak_gap. A shared endpoint counts once.
    overlap = (group_gap + peak_gap + d - b) // 2 + 1

    extra = group - regular
    all_riders = n * regular + (group_gap + 1) * extra
    peak_riders = (peak_gap + 1) * regular + overlap * extra
    return base * all_riders + (peak - base) * peak_riders

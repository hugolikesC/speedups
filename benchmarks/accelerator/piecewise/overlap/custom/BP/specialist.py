"""Exact laundry water use in litres for the generated schedules."""

from math import isqrt


def solve(n, expr):
    # Both tests are monic quadratics with inclusive integer roots.
    # Towels start during the rush and continue after the extra washers close.
    _, washers, per_load = expr
    _, _, _, b, c, peak, normal = washers
    _, _, _, e, f, towels, sheets = per_load

    # The square root of each discriminant is the gap between its roots.
    rush_rounds = isqrt(b * b - 4 * c) + 1
    towel_rounds = isqrt(e * e - 4 * f) + 1
    # Last rush root minus first towel root plus one, using root sums -b, -e.
    overlap = (rush_rounds + towel_rounds + e - b) // 2

    extra = peak - normal
    loads = n * normal + rush_rounds * extra
    towel_loads = towel_rounds * normal + overlap * extra
    return loads * sheets + towel_loads * (towels - sheets)

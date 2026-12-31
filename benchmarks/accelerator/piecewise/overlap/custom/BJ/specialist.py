"""Newspaper printing cost in cents for a single expanded district."""

from math import isqrt


def solve(n, expr):
    # The generated monic quadratic has two integral roots inside the run.
    # Both roots receive the extra section. The price changes at threshold.
    _, sheets, prices = expr
    _, _, _, b, c, expanded, regular = sheets
    _, _, _, _, offset, initial, bulk = prices
    threshold = -offset
    span = isqrt(b * b - 4 * c)
    first = (-b - span) // 2
    copies = span + 1

    # Intersect the district with the first threshold copies.
    early = threshold - first
    if early < 0:
        early = 0
    elif early > copies:
        early = copies

    extra = expanded - regular
    all_sheets = regular * n + extra * copies
    early_sheets = regular * threshold + extra * early
    return bulk * all_sheets + (initial - bulk) * early_sheets

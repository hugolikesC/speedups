"""Signed stock adjustment for a packhouse's single run of deep crates."""

from math import isqrt


def solve(n, expr):
    if n == 0:
        return 0
    _, (_, trays, correction), withdrawn = expr
    _, _, _, b, c, deep, regular = trays
    _, _, _, _, offset, early, late = correction

    # The discriminant is the squared distance between the two end crates.
    gap = isqrt(b * b - 4 * c)
    first = (-b - gap) // 2
    extra = deep - regular

    # The generated change falls within the deep run or just after it.
    # Of the crates before the change, exactly 'first' are regular.
    early_trays = deep * (-offset) - extra * first
    all_trays = regular * n + extra * (gap + 1)
    samples = 2 * withdrawn[5] if gap else withdrawn[5]
    return late * all_trays + (early - late) * early_trays - samples

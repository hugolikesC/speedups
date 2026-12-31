"""Catering total in cents for generated regatta orders of 8 to 200000 boats."""

from math import isqrt


def solve(n, expr):
    _, portions, price = expr
    _, _, _, b, c, eight, four = portions
    _, _, _, d, e, plate, packed = price

    # Both monic quadratics have integer ticket numbers as roots.
    # Eights include both endpoints, while hot meals exclude both.
    crew_gap = isqrt(b * b - 4 * c)
    lunch_gap = isqrt(d * d - 4 * e)

    # The generator guarantees first <= before < last < after.
    # The eights receiving plates run from before + 1 through last.
    hot_eights = (d - b + crew_gap + lunch_gap) // 2
    extra = eight - four
    meals = n * four + (crew_gap + 1) * extra
    hot_meals = (lunch_gap - 1) * four + hot_eights * extra
    return meals * packed + hot_meals * (plate - packed)

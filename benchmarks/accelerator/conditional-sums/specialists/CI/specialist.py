"""Painted area in square decimetres for the ferry deck layout."""

from math import isqrt


def solve(params):
    n = params["n"]
    if n <= 2:
        # The generated aisles occupy every strip on these decks.
        return 0

    # For a monic quadratic with integer roots, the square root of
    # the discriminant is their distance. Only the interior loses a lane.
    lip_sum = -params["well_b"]
    gap = isqrt(lip_sum * lip_sum - 4 * params["well_c"])
    freight = (n - 2) * params["lanes"] - max(0, gap - 1)

    # Completing the square gives a central inclusive interval whose
    # excluded ends have the same length, including exact threshold ties.
    last = params["beam_b"]
    radius = isqrt(last * last + 4 * params["beam_c"])
    margin = (n - radius) // 2
    stop = n - margin
    aisle_sum = -params["aisle_b"]
    distance = isqrt(aisle_sum * aisle_sum - 4 * params["aisle_c"])
    fore = (aisle_sum - distance) // 2
    aft = fore + distance
    wide = stop - margin - (margin <= fore < stop) - (margin <= aft < stop)

    return 10 * (freight * params["freight_dm"] + 2 * wide * params["car_dm"])

"""Exact blank width for the generated concentric gallery layout."""

from math import isqrt


def solve(params):
    n = params["n"]
    if n == 0:
        return 0

    # Complete the square. Subtract one for the open outer boundary.
    centre = -params["core_b"] // 2
    square = centre * centre
    inner = isqrt(square - params["core_c"])
    outer = isqrt(square - params["ring_c"] - 1)
    right = n - 1 - centre
    if outer <= centre and outer <= right:
        core = 2 * inner + 1
        ring = 2 * outer + 1
    else:
        core = 1 + min(inner, centre) + min(inner, right)
        ring = 1 + min(outer, centre) + min(outer, right)

    total = (core * params["feature_mm"]
             + (ring - core) * params["middle_mm"]
             + (n - ring) * params["standard_mm"])

    # Count the door once and sum squared distances separately on each side.
    door = params["door"]
    reach = isqrt(door * door + params["entry_c"] - 1)
    left = min(door, reach)
    right = min(n - 1 - door, reach)
    squares = (left * (left + 1) * (2 * left + 1)
               + right * (right + 1) * (2 * right + 1)) // 6
    return total + (left + right + 1) * params["peak_mm"] - squares * params["fall_mm"]

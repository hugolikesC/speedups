"""Weekly shelf rent for a single access gate and one promotional zone."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # For the monic view predicate, the two root numerators share -b.
    # Their integer bounds include both exact ties.
    axis = -params["view_b"]
    width = isqrt(axis * axis - 4 * params["view_c"])
    start = (axis - width + 1) // 2
    stop = (axis + width) // 2 + 1
    if start < 0:
        start = 0
    if stop > n:
        stop = n

    # Price a single shelf across the aisle, then price its entrance prefix.
    regular = params["regular"]
    premium = params["premium"]
    extra = premium - regular
    uplift = (stop - start) * extra
    whole = n * regular + uplift
    split = -params["tier_c"]
    prefix = split * regular
    if split >= stop:
        prefix += uplift
    elif split > start:
        prefix += (split - start) * extra

    low = params["low_rows"]
    tall = params["tall_rows"]
    rent = tall * whole - (tall - low) * prefix

    gate = -params["gate_c"]
    if gate < n:
        rows = low if gate < split else tall
        rate = premium if start <= gate < stop else regular
        rent -= rows * rate
    return rent * params["bay_cm"]

"""Invoice in cents for a generated packing agreement."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # For each monic quadratic the discriminant is the squared root gap.
    b = params["fragile_b"]
    fragile = 1 + isqrt(b*b - 4*params["fragile_c"])
    g = params["gift_b"]
    gifts = isqrt(g*g - 4*params["gift_c"]) - 1

    threshold = -params["tier_c"]
    standard = params["standard"]
    extra = params["reinforced"] - standard
    sheets = standard*n + extra*fragile

    # Give early parcels sign +1 and discounted parcels sign -1.
    # The break falls within the fragile block or immediately after it.
    # Its signed length is twice the break minus both roots and one.
    balance = standard*(2*threshold - n) + extra*(2*threshold + b - 1)
    first = params["first_rate"]
    bulk = params["bulk_rate"]
    padding = ((first + bulk)*sheets + (first - bulk)*balance) // 2
    return n*params["carton"] + padding + gifts*params["sleeve"]

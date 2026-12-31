"""Exact theatre receipts in cents for a generated pricing calendar."""

from math import isqrt


def solve(params):
    n = params["n"]
    if n < 2:
        # A sole session has the rush fare, the offer and one waiver.
        return 3 * n * params["rush_half"]

    # The promotion polynomial is minus the product of distances to its
    # integer roots. Convert the inclusive dates to a half-open interval.
    b = params["offer_b"]
    gap = isqrt(b * b + 4 * params["offer_c"])
    start = (b - gap) // 2
    stop = start + gap + 1

    # Count half fares affected by each price change. For a change at t
    # the count is 4(n-t) - positive(stop-t) + positive(start-t).
    e = -params["early_c"]
    r = params["rush_c"]
    after_early = 4 * (n - e)
    if stop > e:
        after_early -= stop - e
    if start > e:
        after_early += start - e
    # For n >= 2 the promotion starts strictly before the rush period.
    rush_units = 4 * (n - r)
    if stop > r:
        rush_units -= stop - r

    early = params["early_half"]
    regular = params["regular_half"]
    return ((4 * n - gap - 1) * early
            + after_early * (regular - early)
            + rush_units * (params["rush_half"] - regular)
            + (n - 2) * params["order_fee"])

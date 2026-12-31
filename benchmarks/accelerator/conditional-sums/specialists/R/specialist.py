"""Exact one-call tariff for the generated wagon stays."""

from math import isqrt


def solve(params):
    n = params["n"]
    crew = params["crew_fee"]
    if n < 2:
        return n * crew
    grace = params["grace"]
    paid = n - grace
    if paid <= 0:
        return 2 * crew

    # Start at the ceiling. For remaining headroom u, the discount u is
    # the difference of consecutive values of u*(u+rise)/(2*rise).
    ceiling = params["ceiling"]
    rise = params["rise"]
    gap = ceiling - params["base"]
    stop = gap - paid * rise
    if stop < 0:
        # First strictly negative term of this residue class. Including
        # an exact zero at the ceiling does not change the discount.
        stop = gap % rise - rise
    discount = (gap * (gap + rise) - stop * (stop + rise)) // (2 * rise)
    standing = paid * ceiling - discount

    # The full open window lies inside the stay. Remove the grace hours
    # from its left side, possibly leaving no billable congestion.
    center = params["pb"] // 2
    radius = isqrt(params["pc"] + center * center)
    premium = 2 * radius - 1
    if center - radius + 1 < grace:
        premium = center + radius - grace
        if premium < 0:
            premium = 0

    return 2 * crew + params["wagons"] * (standing + premium * params["extra"])

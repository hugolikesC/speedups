"""Exact sum for CO's fixed three-table blue pigment formula."""


def solve(tables, expr):
    """The expression argument follows the fixed schema documented in README.md."""
    tiles, profiles, blends = tables
    if not tiles or not profiles or not blends:
        return 0

    base = upper = 0
    for wet, drain, top, runoff in profiles:
        base += wet - drain
        upper += top - runoff

    if base and upper:
        first = second = 0
        for load, share, top_load, top_share in blends:
            first += load * share
            second += top_load * top_share
        pigment = base * first + upper * second
    elif base:
        first = 0
        for load, share, _, _ in blends:
            first += load * share
        pigment = base * first
    elif upper:
        second = 0
        for _, _, top_load, top_share in blends:
            second += top_load * top_share
        pigment = upper * second
    else:
        return 0

    if not pigment:
        return 0

    area = 0
    for width, height, margin, patch in tiles:
        border = margin + margin
        area += (width - border) * (height - border) - patch
    return area * pigment

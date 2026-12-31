"""Exact supplier credits for a run of identical cabinets."""

from math import isqrt


def solve(params):
    b = params["lot_b"]
    span = isqrt(b * b - 4 * params["lot_c"])
    # The inclusive lot has span + 1 positions. A nonsingleton lot
    # always has two distinct inspections, one in each half.
    per_door = (span - 1) * params["panel_cents"] if span > 1 else 0
    n = params["n"]
    if n >= 1 - params["qty_c"]:
        per_door += n * params["hinges"] * params["hinge_cents"]
    return params["doors"] * per_door

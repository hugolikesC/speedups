"""Exact permit totals for the generated promenade layouts."""

from math import isqrt


def solve(params):
    n = params["n"]
    if n == 0:
        return 0

    # Both spans fit inside the promenade. The plaza includes its rim.
    p = -params["plaza_b"] // 2
    pr = isqrt(p * p - params["plaza_c"])
    plaza_width = 2 * pr + 1

    # The stage excludes its rim. Test an integer square against one
    # less than the threshold so a tie leaves both sides available.
    s = params["stage_b"] // 2
    threshold = s * s + params["stage_c"]
    if threshold > 0:
        sr = isqrt(threshold - 1)
        stage_width = 2 * sr + 1
        left = max(p - pr, s - sr)
        right = min(p + pr, s + sr)
        overlap = max(0, right - left + 1)
    else:
        stage_width = overlap = 0

    # Each side gets the base allocation. Only plaza sides get the extra.
    street = params["street"]
    extra = params["plaza"] - street
    gates = 1 if n == 1 else 2
    return (street * (2 * n - stage_width)
            + extra * (2 * plaza_width - overlap)
            + gates * params["carts"])

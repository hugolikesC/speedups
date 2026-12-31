"""Cut length in millimetres for the symmetric panel generator."""

from math import isqrt


def solve(params):
    n = params["n"]
    fixing = 2 * (params["fix_w"] + params["fix_h"])
    if n < 2:
        return n * fixing

    # The two row tests are (2*x - span)**2 > span**2 - c.
    # Each count below covers one end of the panel, excluding exact ties.
    span = n - 1
    squared = span * span
    middle = (n - isqrt(squared - params["mid_c"])) // 2
    outer = (n - isqrt(squared - params["side_c"])) // 2
    return 8 * (middle * params["square"]
                + outer * (params["slot_w"] + params["slot_h"])) + 2 * fixing

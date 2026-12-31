"""Exact catalogue cut area from the cubic finite differences of one grade."""


def solve(params):
    n = params["n"]
    if n <= 0:
        return 0
    gain = params["gain"]
    flare = params["flare"]
    first = params["head"] + 2 * params["trim"] + flare

    # For the trimmed head, gain and flare coefficients respectively,
    # the forward differences at grade zero (orders zero through three)
    # are (1,0,1), (4,5,12), (3,14,25), (0,9,14).
    # Sum the Newton basis, clear denominators and factor out n*(n+1).
    slope = 9 * gain + 14 * flare
    offset = 2 * gain + 4 * flare
    remaining = 12 * first * n + (n - 1) * (slope * n + offset)
    return params["pitch"] * n * (n + 1) * remaining // 24

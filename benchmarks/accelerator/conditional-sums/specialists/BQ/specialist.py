"""Total watt-slots for the generated two-group lighting schedules."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # For y = 2*x - (n-1), each solar test uses y*y - square + c.
    # Inside [-r, r] there are r or r+1 points of the required parity.
    square = (n - 1) * (n - 1)
    r = isqrt(square - params["dark_c"] - 1)
    non_dark = r + ((n + r) & 1)
    r = isqrt(square - params["edge_c"])
    off = r + ((n + r) & 1)

    # The two integer roots include both ends of normal hours. Every
    # quiet midpoint is within one sixth of a day of midnight, hence dark.
    b = params["quiet_b"]
    quiet = n - 1 - isqrt(b * b - 4 * params["quiet_c"])

    street = params["street"]
    full = params["full_w"]
    per_lamp = (n - non_dark) * full + (non_dark - off) * params["edge_w"]
    return (n * params["cabinet"] + (street + params["crossings"]) * per_lamp
            - quiet * street * (full - params["low_w"]))

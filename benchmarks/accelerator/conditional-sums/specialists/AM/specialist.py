"""Total displayed studio quotes on the generated booking grid."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # Each monic quadratic has integer roots. Their distance is the
    # square root of its discriminant, even when both endpoints coincide.
    set_b = params["set_b"]
    quiet_b = params["quiet_b"]
    sun_b = params["sun_b"]
    set_gap = isqrt(set_b * set_b - 4 * params["set_c"])
    quiet_gap = isqrt(quiet_b * quiet_b - 4 * params["quiet_c"])
    sun_gap = isqrt(sun_b * sun_b - 4 * params["sun_c"])

    # Quiet time begins while the set is available or at its removal.
    # Only the slots from removal through the last quiet start qualify.
    quiet_only = 1 + (quiet_gap - quiet_b - set_gap + set_b) // 2
    return (
        n * params["session"]
        - (set_gap - 1) * params["set_credit"]
        - quiet_only * params["quiet_credit"]
        + (n - sun_gap - 1) * params["lamp_fee"]
    )

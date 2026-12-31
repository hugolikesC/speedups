"""Exact watt-minutes for the drying cabinet's programmed fan curves."""

from math import isqrt


def solve(params):
    n = params["n"]
    if not n:
        return 0

    # Remaining minutes run from n down to 1. Strict comparisons put
    # equality in the lower fan mode at each threshold.
    square = n * n
    below_wet = isqrt(square - params["wet_gap"])
    idle = isqrt(square - params["dry_gap"])
    energy = (n * params["controller"]
              + (n - below_wet) * params["gentle"]
              + (below_wet - idle) * params["main_fan"]
              + idle * params["idle"])

    # The exhaust condition is (2*x - n)^2 <= disc. The positive
    # threshold excludes both endpoints x=0 and x=n automatically.
    disc = square + 4 * params["vent_gap"]
    if disc >= 0:
        radius = isqrt(disc)
        minutes = radius + 1 - ((n - radius) & 1)
        energy += minutes * params["exhaust"]
    return energy

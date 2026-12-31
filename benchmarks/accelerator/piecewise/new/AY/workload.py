"""District heating bill for a building with a synthetic load duration curve."""

from math import isqrt
from random import Random


def _tariff(seed):
    rng = Random(seed)
    low = rng.randint(20, 90)
    reserved = low + rng.randint(8, 48)
    unit = rng.randint(5, 11)
    extra = rng.randint(2, 5)
    watch = rng.choice((36, 40, 45, 49))
    critical = rng.choice((64, 70, 75, 81))
    moderate = rng.randint(25, 75)
    severe = 2 * moderate + rng.randint(0, 45)
    return low, reserved, unit, extra, watch, critical, moderate, severe


def generate(seed, n):
    low, reserved, unit, extra, watch, critical, moderate, severe = _tariff(seed)
    rated = max(reserved, low + n - 1)
    heat = ("+", low, "x")
    overage = ("if", ">", 0, 1, low - reserved,
               ("*", extra, ("-", heat, reserved)), 0)
    # Squared flow is integral in these units. Rounding the two thresholds
    # down preserves strict comparisons while keeping coefficients bounded.
    first = low * low - watch * rated**2 // 100
    second = low * low - critical * rated**2 // 100
    network = ("if", ">", 1, 2 * low, second, severe,
               ("if", ">", 1, 2 * low, first, moderate, 0))
    return n, ("+", ("+", ("*", unit, heat), overage), network)


def direct(n, expr):
    _, (_, (_, unit, heat), overage), network = expr
    low = heat[1]
    _, extra, (_, _, reserved) = overage[5]
    severe, lower = network[5:]
    moderate = lower[5]
    # The integer square roots give the last loads below or at each limit.
    first = isqrt(low * low - lower[4])
    second = isqrt(low * low - network[4])
    total = 0
    for delivered in range(low, low + n):
        total += unit * delivered
        if delivered > reserved:
            total += extra * (delivered - reserved)
        if delivered > second:
            total += severe
        elif delivered > first:
            total += moderate
    return total

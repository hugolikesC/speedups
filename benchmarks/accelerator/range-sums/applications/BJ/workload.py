"""Pairwise spacing errors on a print head calibration strip."""

from random import Random


def _squared_error(slope, curvature):
    later = ("var", 0)
    earlier = ("var", 1)
    separation = ("-", later, earlier)
    rate = ("+", slope, ("*", curvature, ("+", later, earlier)))
    miss = ("*", separation, rate)
    return ("*", miss, miss)


def generate(seed, n):
    """Sample a signed calibration curve, independent of strip length."""
    rng = Random(seed)
    slope = rng.getrandbits(9) - 256
    curvature = 1 + rng.getrandbits(2)
    if rng.getrandbits(1):
        curvature = -curvature
    return ((n,), (0, 1)), _squared_error(slope, curvature)


def direct(bounds, expr):
    """Visit every pair of distinct nominal positions exactly once."""
    (n,), (base, stride) = bounds
    _, slope, (_, curvature, _) = expr[1][2]
    total = 0
    for later in range(n):
        for earlier in range(base + stride * later):
            miss = (later - earlier) * (slope + curvature * (later + earlier))
            total += miss * miss
    return total

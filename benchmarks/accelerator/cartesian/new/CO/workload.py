"""Squared contact misalignment in a circuit board test fixture."""

from random import Random


def _deviation(rng, radius):
    return rng.randrange(radius + 1) - rng.randrange(radius + 1)


def _lot(rng, count, bias, drift, spread):
    # Common registration bias for a batch, then placement and span variation.
    x0 = _deviation(rng, bias)
    y0 = _deviation(rng, bias)
    for _ in range(count):
        dx = x0 + _deviation(rng, drift)
        dy = y0 + _deviation(rng, drift)
        pitch = _deviation(rng, spread)
        skew = _deviation(rng, spread)
        yield (
            10_000 + dx - pitch, 25_000 + dy - skew,
            90_000 + dx + pitch, 25_000 + dy + skew,
        )


def _seating(rng):
    # Small rotation about the midpoint shifts the two ends in opposite ways.
    dx = _deviation(rng, 14)
    dy = _deviation(rng, 14)
    tilt = _deviation(rng, 6)
    return dx, dy - tilt, dx, dy + tilt


def _square(k):
    placed_pad = ("+", ("col", 0, k), ("col", 2, k))
    miss = ("-", placed_pad, ("col", 1, k))
    return ("*", miss, miss)


def generate(seed, n):
    """Return pad coordinates, probe coordinates, seating offsets and a formula."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected an integer n from 1 through 8192")
    rng = Random(seed)
    pads = tuple(_lot(rng, n, 25, 30, 12))
    probes = tuple(_lot(rng, (n + 15) // 16, 12, 10, 5))
    seatings = tuple(_seating(rng) for _ in range((n + 3) // 4))
    left = ("+", _square(0), _square(1))
    right = ("+", _square(2), _square(3))
    return (pads, probes, seatings), ("+", left, right)

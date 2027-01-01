"""Count contrast samples during a registration scan of an oversized photo.

A horizontal scan line travels down the print toward the registration
origin and continues past it. Its signed height y is rounded down to a
millimetre. Each sweep checks a margin strip, with extra white reference
samples during startup. One or both margins also bear a diamond mark
centred at height zero. Each mark includes both tips on its sampling grid.
"""

from math import isqrt
from random import Random


def _diamond(radius, density):
    # At height y the horizontal cross section spans 2*(radius - abs(y))
    # millimetres. Sampling both ends adds one point, even at a tip.
    distance = ("if", "y", "<", 0, 1, 0, ("-", 0, "y"), "y")
    points = ("-", 1 + 2*density*radius, ("*", 2*density, distance))
    return ("if", "y", "<=", 1, 0, -radius*radius, points, 0)


def generate(seed, n):
    rng = Random(seed)
    top = rng.randint(310, 540)
    travel = top + rng.randint(300, 520)
    intervals = max(2, n - 1)
    # Match the scan pitch to the print height. On very long scans, lower
    # both integers of the ratio so the starting numerator stays in range.
    step = min(travel, 10**15 // intervals)
    d = (step * intervals + travel - 1) // travel
    if step % d == 0:
        step += 1
    b = top*d + rng.randrange(d)

    warmup = rng.randint(3, 12)
    regular = rng.randint(8, 24)
    opening = regular + rng.randint(16, 48)
    strip = ("if", "x", "<", 0, 1, -warmup, opening, regular)
    density = rng.randint(2, 8)
    left = _diamond(rng.randint(16, 32), density)
    right = _diamond(rng.randint(6, 14), density) if rng.randrange(2) else 0
    return n, -step, b, d, ("+", strip, ("+", left, right))


def direct(n, a, b, d, expr):
    """Count the sample points across each visible mark one sweep at a time."""
    _, strip, (_, left, right) = expr
    warmup, opening, regular = -strip[5], strip[6], strip[7]
    left_radius = isqrt(-left[5])
    right_radius = isqrt(-right[5]) if right else -1
    density = left[6][2][1] // 2

    samples = 0
    for x in range(n):
        samples += opening if x < warmup else regular
        distance = abs((a*x + b) // d)
        if distance <= left_radius:
            samples += 2 * (left_radius - distance) * density + 1
        if distance <= right_radius:
            samples += 2 * (right_radius - distance) * density + 1
    return samples

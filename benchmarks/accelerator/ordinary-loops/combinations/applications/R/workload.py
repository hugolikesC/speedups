"""Estimate storm runoff through a stream cross section in microlitres.

Every two seconds a survey records the width and uniform depth in
millimetres and the average speed in each half of the stream in mm/s.
Use the opening readings for each interval. Each reading has its own
constant trend over the rising part of the storm. Longer runs simply
extend those trends. Each cubic millimetre is one microlitre. With
zero intervals the estimate is zero.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.randint(1200, 6000)
    depth = rng.randint(80, 400)
    left = rng.randint(100, 800)
    right = rng.randint(100, 800)
    widening = rng.randint(1, 5)
    rise = rng.randint(1, 3)
    left_gain = rng.randint(0, 3)
    right_gain = rng.randint(1, 3)
    return n, width, depth, left, right, widening, rise, left_gain, right_gain


def total(n, width, depth, left, right, widening, rise, left_gain, right_gain):
    volume = 0
    for t in range(n):
        # Two seconds cancel the half-width factor, even for odd widths.
        area = width * depth
        volume += area * (left + right)
        width += widening
        depth += rise
        left += left_gain
        right += right_gain
    return volume


def check(n, width, depth, left, right, widening, rise, left_gain, right_gain):
    """Sum the area polynomial against each side's speed trend."""
    # At interval t the full area is a + b*t + c*t**2.
    a = width * depth
    b = width * rise + depth * widening
    c = widening * rise

    # Sums of t, t squared and t cubed from zero through n - 1.
    linear = n * (n - 1) // 2
    square = n * (n - 1) * (2 * n - 1) // 6
    cube = linear * linear
    areas = a * n + b * linear + c * square
    weighted = a * linear + b * square + c * cube
    left_volume = left * areas + left_gain * weighted
    right_volume = right * areas + right_gain * weighted
    return left_volume + right_volume

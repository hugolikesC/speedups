"""Score a label printer's grid of paired feed settings.

The right roller should advance a fixed number of encoder ticks farther
than the left. Aligned pairs form a diagonal. Every test costs a fixed
number of points plus a penalty proportional to the eighth power of
the error in ticks, giving severe misalignment much more weight.
The result sums points for all tested pairs. An empty grid costs zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = isqrt(n)
    height = (n + width // 2) // width if width else 0
    pitch = rng.randint(2, 5)
    left_start = rng.randint(40, 90)
    lead = rng.randint(1, 8)
    right_start = left_start + lead + rng.randint(-7, 7)
    left_stop = left_start + width * pitch
    right_stop = right_start + height * pitch
    fee = rng.randint(2, 12)
    weight = rng.randint(1, 4)
    return left_start, left_stop, right_start, right_stop, pitch, lead, fee, weight


def total(left_start, left_stop, right_start, right_stop, pitch, lead, fee, weight):
    points = 0
    for left in range(left_start, left_stop, pitch):
        for right in range(right_start, right_stop, pitch):
            error = right - left - lead
            fourth = (error * error)**2
            points += fee + weight * fourth * fourth
    return points


def check(left_start, left_stop, right_start, right_stop, pitch, lead, fee, weight):
    # Every pair on a diagonal has the same difference in roller settings.
    width = len(range(left_start, left_stop, pitch))
    height = len(range(right_start, right_stop, pitch))
    points = width * height * fee
    for diagonal in range(1 - width, height):
        # Row = column + diagonal. Intersect the two valid index ranges.
        first = max(0, -diagonal)
        stop = min(width, height - diagonal)
        miss = abs(right_start - left_start + diagonal * pitch - lead)
        points += (stop - first) * weight * miss**8
    return points

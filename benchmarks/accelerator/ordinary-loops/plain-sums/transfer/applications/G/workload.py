"""Find the longest uninterrupted run of valid light sensor readings.

Each slot holds a 12-bit reading from 0 to 4095 or the missing value -1.
Zero is a valid reading in darkness. The result counts consecutive samples
and is zero for an empty sequence or one containing only missing values.
"""

from itertools import pairwise
from random import Random


def generate(seed, n):
    rng = Random(seed)
    missing = -1
    readings = [missing if rng.randrange(32) == 0 else rng.randrange(4096)
                for _ in range(n)]
    return readings, missing


def total(readings, missing):
    longest = current = 0
    for reading in readings:
        if reading == missing:
            longest = max(longest, current)
            current = 0
        else:
            current += 1
    return max(longest, current)


def check(readings, missing):
    """Count the slots between consecutive gaps, including both ends."""
    gaps = [-1]
    gaps.extend(i for i, value in enumerate(readings) if value == missing)
    gaps.append(len(readings))
    return max(right - left - 1 for left, right in pairwise(gaps))

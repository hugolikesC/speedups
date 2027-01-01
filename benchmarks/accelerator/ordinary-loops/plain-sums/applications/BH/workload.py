"""Accumulate the third raw moment of a slice of an integer calibration ramp.

The recording starts at a fixed digital count and rises by the same number
of counts per sample. Retain every second or third sample in the slice.
The sum of cubed readings, in counts cubed, is the numerator of the third
raw moment. An empty slice contributes zero.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    stride = rng.choice((2, 3))
    initial = rng.randint(1, 5)
    rise = rng.randint(1, 5)
    if distant:
        start += 10**10
    return start, start + n * stride, stride, initial, rise


def total(start, stop, stride, initial, rise):
    return sum((initial + rise * index)**3 for index in range(start, stop, stride))


def check(start, stop, stride, initial, rise):
    n = (stop - start) // stride
    step = stride * rise
    centre = 2 * (initial + start * rise) + (n - 1) * step
    # Twice each reading is centre + step*d for d = 1-n, 3-n, ..., n-1.
    # The odd powers of d cancel and sum(d**2) = n*(n**2-1)/3.
    return n * centre * (centre**2 + step**2 * (n**2 - 1)) // 8

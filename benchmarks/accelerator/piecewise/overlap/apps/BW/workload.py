"""Estimate exposure time in seconds for a sequence of film frames.

A high-contrast scene needs several passes at different exposures.
An overlapping selection needs finer scans that take longer per pass.
The estimate excludes film transport and setup.
"""

from math import isqrt
from random import Random


def _window(first, last, inside, outside):
    # (x - first)(x - last) includes both endpoints when nonpositive.
    return ("if", "<=", 1, -(first + last), first * last, inside, outside)


def generate(seed, n):
    rng = Random(seed)
    # Interleave the endpoints so all four combinations occur on the reel.
    dark, fine, dark_end, fine_end = sorted(rng.sample(range(1, n - 1), 4))
    passes = _window(dark, dark_end, rng.randint(2, 3), 1)
    normal = rng.randint(1, 4)
    seconds = _window(fine, fine_end, normal + rng.randint(2, 6), normal)
    return n, ("*", passes, seconds)


def _settings(window):
    # The discriminant is the square of the distance between frame numbers.
    _, _, _, b, c, inside, outside = window
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2, inside, outside


def direct(n, expr):
    dark, dark_end, bracket, single = _settings(expr[1])
    fine, fine_end, detailed, normal = _settings(expr[2])
    total = 0
    for frame in range(n):
        passes = bracket if dark <= frame <= dark_end else single
        seconds = detailed if fine <= frame <= fine_end else normal
        total += passes * seconds
    return total

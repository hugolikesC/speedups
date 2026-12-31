"""Exposure seconds for a film reel with two overlapping selections."""

from math import isqrt


def solve(n, expr):
    # Both tests are monic and inclusive, with integer roots on the reel.
    # Their endpoints satisfy dark < fine < dark_end < fine_end.
    _, _, _, db, dc, bracket, single = expr[1]
    _, _, _, fb, fc, detailed, normal = expr[2]
    dark_gap = isqrt(db * db - 4 * dc)
    fine_gap = isqrt(fb * fb - 4 * fc)

    # Each gap is the distance between roots. Count dark_end - fine + 1.
    overlap = (dark_gap + fine_gap + fb - db) // 2 + 1
    premium = detailed - normal
    reel_seconds = n * normal + (fine_gap + 1) * premium
    dark_seconds = (dark_gap + 1) * normal + overlap * premium
    return single * reel_seconds + (bracket - single) * dark_seconds

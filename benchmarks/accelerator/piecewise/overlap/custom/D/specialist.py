"""Total concert lighting energy in joules for the generated cue sheets."""

from math import isqrt


def solve(n, expr):
    # Both quadratics have integer roots and join < brighten < leave < dim.
    _, fixtures, watts = expr
    _, _, _, b, c, full, base = fixtures
    _, _, _, e, f, high, low = watts

    # The extra bank includes both roots. The bright cue excludes both.
    bank_gap = isqrt(b * b - 4 * c)
    cue_gap = isqrt(e * e + 4 * f)
    # Subtract the lower cue root (brighten - 1) from the upper bank
    # root (leave - 1) to count seconds shared by the two windows.
    overlap = (bank_gap + cue_gap - b - e) // 2

    extra = full - base
    fixture_seconds = base * n + extra * (bank_gap + 1)
    bright_seconds = base * (cue_gap - 1) + extra * overlap
    return low * fixture_seconds + (high - low) * bright_seconds

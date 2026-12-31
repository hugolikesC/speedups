"""Inspection seconds for the generated cabinet runs of 8 to 200000 frames."""

from math import isqrt


def solve(n, expr):
    # Both monic quadratics have integer roots within the run.
    # The trial lot includes its endpoints. Downtime excludes both.
    _, checks, seconds = expr
    _, _, _, b, c, full, sample = checks
    _, _, _, e, f, handheld, fixture = seconds
    lot = isqrt(b * b - 4 * c) + 1
    down = isqrt(e * e - 4 * f) - 1

    # On a doubled scale each frame spans two units. The window centres
    # are -b and -e and their radii are lot and down. Partial overlap is
    # the sum of radii less the separation, capped at the shorter window.
    shared = max(0, min(lot, down, (lot + down - abs(b - e)) // 2))

    extra = full - sample
    all_checks = n * sample + lot * extra
    slow_checks = down * sample + shared * extra
    return all_checks * fixture + slow_checks * (handheld - fixture)

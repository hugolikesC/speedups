"""Count weighted samples in three horizontal disk sections."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, inner, (_, maps, light) = expr
    outer = inner[6]
    focus = -inner[3] // 2
    lamp = -light[3] // 2
    square = focus * focus
    high_radius = isqrt(square - inner[4])
    mid_radius = isqrt(square - outer[4])
    # Squared distances are integers and the light excludes its rim.
    lit_radius = isqrt(lamp * lamp - light[4] - 1)

    high_lo, high_hi = max(0, focus - high_radius), min(n, focus + high_radius + 1)
    mid_lo, mid_hi = max(0, focus - mid_radius), min(n, focus + mid_radius + 1)
    lit_lo, lit_hi = max(0, lamp - lit_radius), min(n, lamp + lit_radius + 1)

    base = outer[6]
    middle = outer[5] - base
    extra = inner[5] - outer[5]
    samples = base * n + middle * (mid_hi - mid_lo) + extra * (high_hi - high_lo)
    lit_samples = (
        base * (lit_hi - lit_lo)
        + middle * max(0, min(mid_hi, lit_hi) - max(mid_lo, lit_lo))
        + extra * max(0, min(high_hi, lit_hi) - max(high_lo, lit_lo))
    )
    return (maps + light[6]) * samples + (light[5] - light[6]) * lit_samples

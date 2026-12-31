"""Per-row shading sample budget for a display with a circular lens mask."""

from math import isqrt
from random import Random


def _layout(seed, n):
    rng = Random(seed)
    span = max(0, n - 1)
    center = span // 2
    lens_radius = span * rng.randint(40, 48) // 100
    lens_y = span * rng.randint(0, 12) // 100
    shift = span * rng.randint(6, 21) // 100
    focus = center + rng.choice((-shift, shift))
    focus_y = span * rng.randint(0, 4) // 100
    inner = span * rng.randint(6, 11) // 100
    outer = max(inner + 1, span * rng.randint(20, 32) // 100)
    medium = rng.choice((2, 4))
    high = medium * rng.choice((2, 4))
    return (center, lens_y, lens_radius), (focus, focus_y, inner, outer), medium, high


def generate(seed, n):
    lens, gaze, medium, high = _layout(seed, n)
    cx, cy, radius = lens
    gx, gy, inner, outer = gaze
    offset = gx * gx + gy * gy
    shoulder = ("if", "<=", 1, -2 * gx, offset - outer * outer, medium, 1)
    shading = ("if", "<=", 1, -2 * gx, offset - inner * inner, high, shoulder)
    return n, ("if", ">", 1, -2 * cx, cx * cx + cy * cy - radius * radius, 0, shading)


def direct(n, expr):
    # Project the visible circle and both sampling rings onto this row.
    center = -expr[3] // 2
    visible = isqrt(center * center - expr[4])
    shading = expr[6]
    shoulder = shading[6]
    focus = -shading[3] // 2
    near = isqrt(focus * focus - shading[4])
    far = isqrt(focus * focus - shoulder[4])
    high, medium, low = shading[5], shoulder[5], shoulder[6]
    total = 0
    for x in range(max(0, center - visible), min(n, center + visible + 1)):
        distance = abs(x - focus)
        total += high if distance <= near else medium if distance <= far else low
    return total

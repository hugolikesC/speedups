"""Exact missing pixel total for the generated parabolic viewport shifts."""

from math import isqrt


def _lengths(center, base_constant, extra_constant):
    """Count active frames about the same doubled center on one axis."""
    square = center * center
    # The base polynomial has integral roots. Both roots are excluded.
    span = isqrt(square + 4 * base_constant)
    if span <= 1:
        return 0, 0
    disc = square - 4 * extra_constant
    if disc < 0:
        return span - 1, 0
    # Inclusive extra window. Only offsets of the center's parity occur.
    radius = isqrt(disc)
    return span - 1, radius + 1 - ((center ^ radius) & 1)


def _shared(a, b, gap):
    """Intersect two frame runs given their lengths and doubled center distance."""
    cross = (a + b - gap) // 2
    if cross <= 0:
        return 0
    if a < cross:
        return a
    if b < cross:
        return b
    return cross


def solve(params):
    """Sum missing pixels for the generator's unclipped timing windows."""
    cx, cy = params["pb"], params["rb"]
    x, x_extra = _lengths(cx, params["pc"], params["qc"])
    y, y_extra = _lengths(cy, params["rc"], params["sc"])
    gap = abs(cx - cy)
    height = params["height"]
    lift, more = params["lift"], params["lift_extra"]

    # Count rows unavailable across the entire width. For each horizontal
    # shift, sum the remaining cached height over just its active frames.
    lost = params["width"] * (y * lift + y_extra * more)
    base = x * height - lift * _shared(x, y, gap) - more * _shared(x, y_extra, gap)
    extra = (x_extra * height - lift * _shared(x_extra, y, gap)
             - more * _shared(x_extra, y_extra, gap))
    return lost + params["pan"] * base + params["pan_extra"] * extra

"""Raw storage for side-by-side previews of nested square image crops."""

from random import Random


def generate(seed, n):
    """Choose a packed pixel format and a gutter for this set of previews."""
    if not 0 <= n <= 10**12:
        raise ValueError("expected zero to one trillion crop radii")
    rng = Random(seed)
    channels = 3 + rng.getrandbits(1)
    channel_bytes = 1 + rng.getrandbits(1)
    gap = (1, 2, 4, 8)[rng.getrandbits(2)]

    bounds = ((n,), (0, 1))
    outer = ("+", 1, ("*", 2, ("var", 0)))
    inner = ("+", 1, ("*", 2, ("var", 1)))
    width = ("+", ("+", outer, inner), gap)
    expr = ("*", channels * channel_bytes, ("*", outer, width))
    return bounds, expr


def direct(bounds, expr):
    """Count the bytes of every comparison canvas at its native resolution."""
    (levels,), (start, slope) = bounds
    _, pixel_bytes, (_, height, width) = expr
    _, (_, left, right), gap = width
    _, base_height, (_, height_step, _) = height
    _, base_left, (_, left_step, _) = left
    _, base_right, (_, right_step, _) = right
    total = 0
    for outer_radius in range(levels):
        rows = base_height + height_step * outer_radius
        column_bytes = pixel_bytes * rows
        fixed_width = base_left + left_step * outer_radius + gap
        for inner_radius in range(start + slope * outer_radius):
            right_pixels = base_right + right_step * inner_radius
            total += column_bytes * (fixed_width + right_pixels)
    return total

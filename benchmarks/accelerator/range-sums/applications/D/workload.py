"""Total blank area for a series of square gatefold proofs, in mm²."""

from random import Random


def _layout(minimum_flap, pitch, gap, bleed):
    side = ("+", 2 * minimum_flap + gap, ("*", 2 * pitch, ("var", 0)))
    flap = ("+", minimum_flap, ("*", pitch, ("var", 1)))
    height = ("+", side, 2 * bleed)
    width = ("+", height, ("*", 2, flap))
    return ("*", height, width)


def generate(seed, n):
    rng = Random(seed)
    minimum_flap = rng.randint(35, 55)
    pitch = rng.randint(1, 4)
    gap = rng.randint(2, 6)
    bleed = rng.randint(2, 4)
    return ((n,), (1, 1)), _layout(minimum_flap, pitch, gap, bleed)


def direct(bounds, expr):
    """Sum each proof separately, sharing dimensions within a panel size."""
    (sizes,), (first_count, count_step) = bounds
    _, height_spec, width_spec = expr
    _, side, bleed_pair = height_spec
    _, first_side, (_, side_step, _) = side
    _, copies, flap = width_spec[2]
    _, first_flap, (_, flap_step, _) = flap
    first_height = first_side + bleed_pair
    flap_pair = copies * first_flap
    width_step = copies * flap_step
    total = 0
    for i in range(sizes):
        height = first_height + side_step * i
        first_width = height + flap_pair
        for j in range(first_count + count_step * i):
            total += height * (first_width + j * width_step)
    return total

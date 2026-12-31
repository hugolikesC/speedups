"""Count solid pixels in a tile design made of concentric diamond rings."""

from random import Random


def generate(seed, n):
    """Choose a rectangular inlay style independently of the ring count."""
    rng = Random(seed)
    base_width = rng.randint(2, 8)
    base_height = rng.randint(3, 10)
    across = rng.randint(1, 4)
    down = rng.randint(1, 3)

    ring = ("var", 0)
    slot = ("var", 1)
    width = ("+", base_width, ("*", across, slot))
    height = ("+", base_height, ("*", down, ("-", ring, slot)))
    return ((n,), (1, 1)), ("*", 4, ("*", width, height))


def direct(bounds, expr):
    """Visit every position of the drawn quadrant using integer pixel sizes."""
    (rings,), (first, growth) = bounds
    _, copies, (_, width, height) = expr
    start_width, width_step = width[1], width[2][1]
    end_height, height_step = height[1], height[2][1]
    pixels = 0
    for ring in range(rings):
        w = start_width
        h = end_height + height_step * ring
        for _ in range(first + growth * ring):
            pixels += w * h
            w += width_step
            h -= height_step
    # Every quadrant has the same area, including its own starting axis.
    return copies * pixels

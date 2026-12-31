"""Total raw brush weight across overlapping triangular stencil layers."""

from random import Random


def generate(seed, n):
    """Return layer, strip and pixel ranges with their weight expression."""
    rng = Random(seed)
    floor = rng.randint(1, 5)
    gain = rng.randint(1, 8)
    layer = ('var', 0)
    strip = ('var', 1)
    pixel = ('var', 2)
    down = ('-', ('+', layer, 1), strip)
    right = ('-', ('+', strip, 1), pixel)
    left = ('+', pixel, 1)
    kernel = ('*', down, ('*', right, left))
    return ((n,), (1, 1), (1, 0, 1)), ('+', floor, ('*', gain, kernel))


def direct(bounds, expr):
    """Visit each pixel of each strip, including overlaps across layers."""
    floor = expr[1]
    gain = expr[2][1]
    first_height, height_step = bounds[1]
    first_width, _, width_step = bounds[2]
    total = 0
    for layer in range(bounds[0][0]):
        height = first_height + height_step * layer
        for strip in range(height):
            width = first_width + width_step * strip
            row_gain = gain * (height - strip)
            for pixel in range(width):
                total += floor + row_gain * (width - pixel) * (pixel + 1)
    return total

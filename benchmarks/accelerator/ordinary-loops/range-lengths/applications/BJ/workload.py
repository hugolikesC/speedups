"""Count thumbnails needed to render a series of contact sheets.

Sheet size i has i + 1 rows and i + 2 columns, with one thumbnail per
cell. Starting near size zero, the renderer takes every second or third
size. The result counts all placements across the selected sheets.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(0, 10)
    step = rng.choice((2, 3))
    return base, n * step, step


def total(base, span, step, /):
    return sum((i + 1) * (i + 2) for i in range(base, base + span, step))


def check(base, span, step, /):
    # Substitute i = base + step*k and sum the constant, linear and
    # quadratic terms for k from zero through count - 1.
    count = (span + step - 1) // step
    linear = count * (count - 1) // 2
    squares = count * (count - 1) * (2 * count - 1) // 6
    return (count * (base + 1) * (base + 2)
            + (2 * base + 3) * step * linear
            + step * step * squares)

"""Sum signed rectangle areas in square grid units during a graphics scale test.

At each descending position a unit square is scaled horizontally by the
position plus one margin and vertically by the position plus two margins.
A collapsed rectangle contributes zero. Reversing just one axis makes the
area negative, while reversing both restores the original orientation.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = 10**10 + rng.randrange(10)
    spacing = rng.randint(1, 3)
    margin = rng.randint(1, 5)
    return base, n * spacing, -spacing, margin


def total(base, span, step, margin, /):
    area = 0
    for position in range(base, base - span, step):
        area += (position + margin) * (position + 2 * margin)
    return area


def check(base, span, step, margin, /):
    # At index k both initial side lengths have changed by k * step.
    # Expand their product and sum the constant, linear and quadratic terms.
    spacing = -step
    count = (span + spacing - 1) // spacing
    width = base + margin
    height = base + 2 * margin
    indices = count * (count - 1) // 2
    squares = count * (count - 1) * (2 * count - 1) // 6
    return (
        count * width * height
        + step * (width + height) * indices
        + step * step * squares
    )

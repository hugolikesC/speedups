"""Estimate the area to paint on the first brick of each staggered row.

The layout uses dry-stacked bricks with dimensions in centimetres. The
signed stagger changes how much is cut off at the left edge from one row
to the next. When a joint lands on the edge, the first brick is whole.
The answer is the visible area of these first bricks in square centimetres.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Shift the joints by a half, third or quarter of a brick per row.
    length, step = rng.choice(((18, 6), (20, 10), (21, 7), (22, 11), (24, 6), (24, 8)))
    height = rng.randint(5, 8)
    first_cut = rng.randrange(0, length, step)
    stagger = rng.choice((-step, step))
    return n, length, height, first_cut, stagger


def total(n, length, height, first_cut, stagger):
    return sum(
        height * (length - (stagger * i + first_cut) % length)
        for i in range(n)
    )


def check(n, length, height, first_cut, stagger):
    # Move the first joint directly, keeping it in the interval (0, length].
    width = length - first_cut
    area = 0
    for _ in range(n):
        area += width * height
        width -= stagger
        if width <= 0:
            width += length
        elif width > length:
            width -= length
    return area

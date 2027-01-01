"""Find the cubic millimetres of plastic in a run of molded spacers.

The shop makes one rectangular spacer of each size, with a square hole
through its full thickness. Dimensions and increments are in millimetres.
Each dimension advances after molding the current size. The hole grows
no faster than either outside edge, so it always fits. An empty run uses
no plastic.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    length = rng.randint(70, 120)
    width = rng.randint(40, 65)
    thickness = rng.randint(4, 15)
    hole = rng.randint(8, 30)
    length_step = rng.randint(3, 6)
    width_step = rng.randint(2, 5)
    thickness_step = rng.randint(1, 3)
    hole_step = rng.randint(1, 2)
    return (n, length, width, thickness, hole,
            length_step, width_step, thickness_step, hole_step)


def total(n, length, width, thickness, hole,
          length_step, width_step, thickness_step, hole_step):
    volume = 0
    for t in range(n):
        face = length * width - hole ** 2
        volume += face * thickness
        length += length_step
        width += width_step
        thickness += thickness_step
        hole += hole_step
    return volume


def check(n, length, width, thickness, hole,
          length_step, width_step, thickness_step, hole_step):
    """Compute each size directly and add the four strips around the hole."""
    volume = 0
    for i in range(n):
        x = length + i * length_step
        y = width + i * width_step
        side = hole + i * hole_step
        depth = thickness + i * thickness_step
        # Two full-width end strips and two strips beside the opening.
        ends = (x - side) * y
        sides = side * (y - side)
        volume += ends * depth + sides * depth
    return volume

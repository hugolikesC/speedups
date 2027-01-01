"""How much material goes into a nested set of open rectangular bins?

All dimensions are in millimetres. The first bin is the smallest. Each
larger bin has room for the previous bin, with clearance along each side
and above its rim. Every floor and wall has the same thickness. The answer
is the combined volume of solid material in cubic millimetres.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    length = rng.randint(120, 240)
    width = rng.randint(70, 115)
    height = rng.randint(40, 90)
    wall = rng.randint(2, 6)
    length_step = 2 * (wall + rng.randint(1, 4))
    width_step = 2 * (wall + rng.randint(1, 4))
    height_step = wall + rng.randint(1, 5)
    return n, length, width, height, wall, length_step, width_step, height_step


def total(n, length, width, height, wall, length_step, width_step, height_step):
    """Subtract each open cavity from the bin's outside volume."""
    volume = 0
    two_walls = 2 * wall
    for _ in range(n):
        outside = length * width * height
        cavity = (length - two_walls) * (width - two_walls) * (height - wall)
        volume += outside - cavity
        length += length_step
        width += width_step
        height += height_step
    return volume


def check(n, length, width, height, wall, length_step, width_step, height_step):
    """Build each layer from a full floor and four nonoverlapping panels."""
    material = 0
    for layer in range(n):
        depth = length + layer * length_step
        span = width + layer * width_step
        rise = height + layer * height_step - wall
        floor = depth * span * wall
        sides = 2 * depth * rise * wall
        # Both end panels fit between the side panels.
        ends = 2 * (span - 2 * wall) * rise * wall
        material += floor + sides + ends
    return material

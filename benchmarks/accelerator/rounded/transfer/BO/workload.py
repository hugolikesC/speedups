"""Budget test liquid for filling a series of cylindrical sample cups.

The rack limits outer radius in proportion to cup depth. The press uses
the largest whole-millimetre die that fits. Rounding down before removing
the wall thickness reduces the liquid bill at a fixed price per litre.
Multiply the returned integer by pi for the exact volume in nanolitres.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    depth = rng.randint(60000, 98000)  # initial inside depth in micrometres
    step = rng.randint(1, 2)  # additional micrometres per design
    wall = rng.randint(1, 3)  # millimetres
    allowance = rng.randint(300, 480)  # nanometres of radius per micrometre

    # Divide the rack allowance in nanometres by one millimetre.
    a, b, d = allowance * step, allowance * depth, 1000000
    # Each square millimetre times one micrometre gives one nanolitre.
    # Expand (depth + step*x) * (y - wall)**2, leaving pi outside.
    c = (depth * wall**2, step * wall**2, -2 * depth * wall, 0,
         -2 * step * wall, depth, 0, 0, step, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    depth, step = c[5], c[8]
    wall = -c[2] // (2 * depth)
    volume = 0
    for x in range(n):
        die_radius = (a * x + b) // d
        inside = die_radius - wall
        volume += inside * inside * (depth + step * x)
    return volume

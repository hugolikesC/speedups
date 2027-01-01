"""Total solid volume of a staircase sculpture in cubic millimetres.

Each recess holds one cube. Its opening grows by a fixed fractional number
of millimetres per step. The cutter rounds each edge down to a whole
millimetre so the cube fits. The resulting volume sets the material budget.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(12, 64)
    d = rng.randint(3, 24)
    b = rng.randrange(d)  # Fractional clearance in the first opening.
    a = d + rng.randrange(1, d)  # Each cut gains one or two millimetres.

    # The cube of base + y contributes only constant, y, y² and y³ terms.
    c = (base**3, 0, 3 * base**2, 0, 0, 3 * base, 0, 0, 0, 1)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    base = c[5] // 3
    volume = 0
    for step in range(n):
        edge = base + (a * step + b) // d
        volume += edge * edge * edge
    return volume

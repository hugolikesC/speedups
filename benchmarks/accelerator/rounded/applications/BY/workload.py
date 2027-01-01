"""Material volume in cubic millimetres for a pottery studio's mold series.

Each size needs an open plaster mold and two solid clay test tiles.
The square cavity widens by one millimetre per size. The press stop
rounds its target depth down to whole millimetres. Each extra millimetre
of depth adds clay to both tiles and plaster to the surrounding walls.
The estimate omits shrinkage and waste.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    side = rng.randint(35, 90)
    wall = rng.randint(8, 18)
    outer = side + 2 * wall
    a = rng.randint(1, 2)
    d = rng.randint(12, 23)
    # Target depth is a fraction of cavity width plus a fixed allowance.
    b = a * side + rng.randint(3, 6) * d

    # One shell and two fills take one outer block plus one cavity.
    # Expand (outer+x)^2 * (y+wall) + (side+x)^2 * y.
    c = (wall * outer * outer, 2 * wall * outer, outer * outer + side * side,
         wall, 2 * (outer + side), 0, 0, 2, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    # The x squared term gives the base thickness, equal to the wall.
    # The mixed term gives four times the distance between wall centres.
    wall = c[3]
    side = c[4] // 4 - wall
    total = 0
    for x in range(n):
        width = side + x
        depth = (a * x + b) // d
        outside = width + 2 * wall
        cavity = width * width * depth
        shell = outside * outside * (depth + wall) - cavity
        total += shell + 2 * cavity
    return total

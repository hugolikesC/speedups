"""Count line segments drawn across frames of a growing fir on a display.

A reveal moves down from the star. The renderer adds a whole level of
branches only when its bottom edge fits. Level j from the top has j pairs
of twigs on each main branch. Each twig carries a fixed spray of needles.
"""

import random


def generate(seed, n):
    rng = random.Random(seed)
    # Use thousandths of a pixel for the reveal speed, offset and spacing.
    a = rng.randint(7, 19)
    d = 125 * rng.randint(192, 384)
    b = rng.randrange(5 * d)

    star = 2 * rng.randint(4, 8)
    branches = rng.randint(6, 12)
    needles = rng.randint(3, 7)
    # Over y filled levels each main branch direction has y*(y+1)
    # twigs. Each twig and its needles cost 1 + needles segments.
    spray = branches * (1 + needles)
    c = (star, 0, branches + spray, 0, 0, spray, 0, 0, 0, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    star = c[0]
    branches = c[2] - c[5]
    needles = c[5] // branches - 1
    total = 0
    for frame in range(n):
        levels = (b + frame * a) // d
        main = levels * branches
        pairs = branches * (levels * (levels + 1) // 2)
        twigs = 2 * pairs
        total += star + main + twigs + twigs * needles
    return total

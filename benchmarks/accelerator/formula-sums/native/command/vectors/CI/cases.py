"""Signed moments of grid points on survey lines.

The offsets u and v place the survey origin inside the grid. Negative
coordinates locate points to its left or below it. The lines include
clipped diagonals, coincident tracks, crossings between lattice points,
and a corner at the far edge of the grid.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    lines = (
        "x + u == y + v and x + u >= -3 and -y < 0",
        "-(x + u) == y + v and 2 * (x + u) > -11 and y + v >= -5",
        "3 * (x + u) == 2 * (y + v)",
        "-6 * (x + u) + 4 * (y + v) == 1",
        "x + u == 0 and y + v < 0 and y + v >= -7",
        "0 == y + v and -x <= u and x + u < 8",
        "2 * x + 2 * u == 3 * (y + v) and x + u - (y + v) == 0",
        "x + u == -2 * (y + v) and 2 * (x + u) + 4 * (y + v) == 0",
        "x + u == y + v and x + u + y + v == -1",
        "2 * (x + u) + y + v == -5 and x + u <= -2 and y + v >= -9",
        "-x == 1 - n and -y == 1 - h and x + u >= 0 and y + v >= 0",
        "x + u == y + v - 1 and -x <= u + 3 and x + u < 4 "
        "and y + v >= -3 and -(y + v) > -5 and x + y + u + v >= -5",
    )
    moments = (
        "1 + x + k * y",
        "k * (x - y)**3 + 2 * x * y",
        "x**2 * y - k * x * y**2 + 1",
        "k * (x + 2 * y)**2 - y**3",
    )
    edges = ((0, 0), (0, 11), (1, 1), (27, 0))
    for group, moment in enumerate(moments):
        for i, line in enumerate(lines):
            if group == 0 and i < len(edges):
                n, h = edges[i]
            elif group < 2:
                n, h = rng.randint(14, 80), rng.randint(14, 80)
            elif group == 2:
                n = rng.randint(10**12, 10**13)
                h = rng.randint(10**12, 10**13)
            else:
                n, h = 10**15, 10**15 - i

            # Leave room for the clipped lines. Even ten times either
            # offset fits the bound on expanded guard coefficients.
            u = -(n // 2) if n < 14 else -rng.randint(7, min(n - 6, 10**14))
            v = -(h // 2) if h < 14 else -rng.randint(7, min(h - 6, 10**14))
            k = rng.choice((-17, -5, -1, 2, 9, 14))
            source = f"sum({moment} for x in range(n) for y in range(h) if {line})"
            yield source, {"n": n, "h": h, "u": u, "v": v, "k": k}

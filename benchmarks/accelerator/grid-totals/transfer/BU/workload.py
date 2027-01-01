"""Count shading samples for a family of simulated crosshatched engravings.

The lower left crossing stays at the origin. The opposite corner (x, y)
must fall inside a faceted oval reserved for an end mark. The design grid
has one crossing per unit in each direction, including both endpoints.
Each crossing gets a base shade and additional samples for every other
crossing along its row and column, to simulate shadows along the grooves.
"""


from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    dx, dy = max(0, width - 1), max(0, height - 1)
    cx, cy = dx // 2, dy // 2
    # The oval's diameters are measured in thousandths of a grid unit.
    dx *= rng.randint(680, 820)
    dy *= rng.randint(680, 820)

    # The artist adjusts one pair of bevels in fixed point. An odd
    # numerator keeps the full 20 fractional bits of the slope.
    q = 1 << 20
    p = q + 2 * rng.randrange(-15000, 15000) + 1
    rules = []
    for u, v in ((4, 1), (-1, 4), (4, -1), (1, 4), (1, -1), (p, q)):
        # Tangents perpendicular to (u, v) bound the projection of the
        # ellipse. Rounding the half-span down is exact on the grid.
        mid = u * cx + v * cy
        reach = isqrt((u * dx) ** 2 + (v * dy) ** 2) // 2000
        rules.append((u, v, mid + reach))
        rules.append((-u, -v, reach - mid))

    base = rng.randint(4, 12)
    row = rng.randint(1, 4)
    col = rng.randint(1, 4)
    # Expand (x + 1)(y + 1)(base + row*x + col*y).
    c = (base, base + row, base + col, row, base + row + col, col,
         0, row, col, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    # Each consecutive pair gives upper and negated lower limits.
    a0, a1 = -rules[1][2], rules[0][2]
    b0, b1 = -rules[3][2], rules[2][2]
    c0, c1 = -rules[5][2], rules[4][2]
    d0, d1 = -rules[7][2], rules[6][2]
    e0, e1 = -rules[9][2], rules[8][2]
    p, q, f1 = rules[10]
    f0 = -rules[11][2]
    base, row, col = c[0], c[3], c[5]

    total = 0
    for x in range(width):
        x4 = 4 * x
        px = p * x
        across = base + row * x
        columns = x + 1
        for y in range(height):
            if not a0 <= x4 + y <= a1:
                continue
            y4 = 4 * y
            if (b0 <= y4 - x <= b1 and c0 <= x4 - y <= c1
                    and d0 <= y4 + x <= d1 and e0 <= x - y <= e1
                    and f0 <= px + q * y <= f1):
                total += columns * (y + 1) * (across + col * y)
    return total

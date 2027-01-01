"""Measure the spread of a shaded, faceted motif in a square-pixel design.

Each retained sample has an unnormalized ink weight base + a*x + b*y. The
score is twice the weighted second moment of the motif about the registration
line y=x. Units are ink weight times squared grid steps.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    side = min(width, height)
    # Preserve the motif's proportions on a wide or tall canvas.
    shift = side // 32
    cx = width // 2 + rng.randint(-shift, shift)
    cy = height // 2 + rng.randint(-shift, shift)
    radius = rng.randint(340, 410)  # thousandths of the shorter side

    # The three normals in each quadrant are near 15, 45 and 75 degrees.
    # An odd q makes the reduced denominator of the shallow slope 2**20.
    p = 1 << 20
    q = 2 * rng.randint(125000, 155000) + 1
    # All facets admit lattice points within 0.334 * side of the center.
    # Choosing matching signs in the steep or shallow pair bounds each
    # axis by 0.416 * side * sqrt(1 + (q/p)**2) < 0.435 * side.
    rules = []
    for u, v in ((1, 1), (p, q), (q, p)):
        for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):
            # Nudge each facet separately for a slightly irregular outline.
            # Project the chosen distance onto the normal, rounding down
            # only after scaling, since the dot product is integral.
            reach = side * (radius + rng.randint(-6, 6))
            bound = isqrt(reach * reach * (u * u + v * v)) // 1000
            nx, ny = sx * u, sy * v
            rules.append((nx, ny, nx * cx + ny * cy + bound))

    base = rng.randint(16, 128)
    a, b = rng.randint(1, 8), rng.randint(1, 8)
    # (base + a*x + b*y) * (x-y)**2
    c = (0, 0, 0, base, -2 * base, base, a, b - 2 * a, a - 2 * b, b)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    p, q, _ = rules[4]
    (ne, nw, se, sw,
     steep_ne, steep_nw, steep_se, steep_sw,
     flat_ne, flat_nw, flat_se, flat_sw) = (w for _, _, w in rules)
    base, a, b = c[3], c[6], c[9]
    total = 0
    for x in range(width):
        px, qx = p * x, q * x
        # Each pair limits y or -y with the same positive divisor.
        # Intersect the six upper and six lower cuts once per column.
        high = min(ne - x, nw + x,
                   min(steep_ne - px, steep_nw + px) // q,
                   min(flat_ne - qx, flat_nw + qx) // p)
        low = -min(se - x, sw + x,
                   min(steep_se - px, steep_sw + px) // q,
                   min(flat_se - qx, flat_sw + qx) // p)
        if low > high:
            continue
        ink = base + a * x
        for y in range(height):
            if low <= y <= high:
                offset = x - y
                total += (ink + b * y) * offset * offset
    return total

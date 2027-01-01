"""Count three-tile lighting cues for an indoor art installation.

The sculpture has one permanent amber tile and one permanent blue tile.
A configuration adds x amber and y blue tiles. Width and height count
the available settings of these two controls, including zero.

The mockup checks the apparent area of the added tiles from five seats.
A tile viewed face on contributes 2**24 area units. Foreshortening makes
the other color less visible. At each seat the target is the appearance
with half the stock of each color installed, rounded down separately.
The permitted deviation is a common percentage of the root sum of
squares of the two full-stock areas, rounded down to whole area units.

A cue lights an amber tile, a blue tile, then a different third tile.
The closing effect is chosen from a palette for that third tile's color.
Count all configuration and cue combinations that meet every seat's
lower and upper area limits.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    unit = 1 << 24
    stock_a = max(0, width-1)
    stock_b = max(0, height-1)
    tolerance = rng.randint(28, 33)

    def visible(lo, hi):
        # Odd weights in disjoint ranges of sixty-fourths give five
        # distinct directions. Each is coprime to the full tile weight.
        return rng.randrange((lo << 18)+1, hi << 18, 2)

    # On a square of side N+1 the exact bands touch a disk of radius
    # R = N*tolerance/100. Rounding the limits down preserves all integer
    # area tests. For N >= 127, a square of half-side 0.19*N fits inside,
    # while the outer seats bound both coordinate offsets by 0.414*N.
    # Distinct outward unit normals have dot product below 0.957. Rounding
    # a point R+0.75 along any normal to the nearest lattice point violates
    # just that limit, since the rounding error is at most sqrt(1/2)
    # and 0.957*(R+0.75) + sqrt(1/2) < R.
    seats = ((visible(9, 10), unit), (visible(31, 33), unit),
             (visible(63, 64), unit), (unit, visible(31, 33)),
             (unit, visible(9, 10)))
    rules = []
    for a, b in seats:
        target = a*(stock_a//2) + b*(stock_b//2)
        area2 = (a*stock_a)**2 + (b*stock_b)**2
        margin = isqrt(tolerance*tolerance*area2)//100
        rules.append((a, b, target+margin))
        rules.append((-a, -b, margin-target))

    # After the two opening choices, x amber and y blue tiles remain.
    # Thus (x+1)*(y+1)*(amber*x+blue*y) counts all distinct cues.
    amber = rng.randint(2, 6)
    blue = rng.randint(2, 6)
    c = (0, amber, blue, amber, amber+blue, blue, 0, amber, blue, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Intersect the five seat limits on blue tiles at each amber count."""
    if not width or not height:
        return 0
    ((a1, b1, high1), (_, _, neg1), (a2, b2, high2), (_, _, neg2),
     (a3, b3, high3), (_, _, neg3), (a4, b4, high4), (_, _, neg4),
     (a5, b5, high5), (_, _, neg5)) = rules
    amber, blue = c[7], c[8]
    total = 0
    for x in range(width):
        v1, v2, v3, v4, v5 = a1*x, a2*x, a3*x, a4*x, a5*x
        # The lower limits use ceil(t/b) = -floor(-t/b).
        low = -min((neg1+v1)//b1, (neg2+v2)//b2, (neg3+v3)//b3,
                   (neg4+v4)//b4, (neg5+v5)//b5)
        high = min((high1-v1)//b1, (high2-v2)//b2, (high3-v3)//b3,
                   (high4-v4)//b4, (high5-v5)//b5)
        if low > high:
            continue
        finishes = amber*x
        count = 0
        for y in range(height):
            if low <= y <= high:
                count += (y+1)*(finishes + blue*y)
        total += (x+1)*count
    return total

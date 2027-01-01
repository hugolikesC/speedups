"""Count tile composites for previews of virtual camera moves.

A layout tool tries integer offsets x tiles right and y tiles down from
the opening view. Twelve framing guides bound the acceptable final aim
point around a subject. Each guide has its own inset for the artwork.

A move spends one frame per tile of horizontal or vertical travel, then
holds the final shot. Each animated frame uses the full canvas covering
both the opening and closing crops. Sum its tile count over all frames
of all approved previews. The framing guides apply only to the end pose.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    cx = width*rng.randint(46, 54)//100
    cy = height*rng.randint(46, 54)//100
    radius = max(1, min(width, height)*rng.randint(34, 40)//100)

    # Four tilted strips and two diagonals surround the subject.
    # A primitive Pythagorean triple gives exact unit normal components
    # a/length and b/length. Even m and odd n are coprime, so b remains
    # at least 2*300*2101 after reducing the slope a/b.
    m = 2*rng.randint(150, 400)
    n = rng.randint(7, 9)*m + 1
    a, b, length = n*n-m*m, 2*n*m, n*n+m*m
    # On square grids of side >= 128, the guide polygon contains a
    # centered square of half-width floor(radius/2). The tilted strips
    # bound both offsets from the center by length*radius/a, at most
    # 25*radius/24. Both squares fit within the grid.
    #
    # Each guide matters. Unit normals have pairwise dot product at
    # most 0.91. Round a point radius+1 along one normal to the nearest
    # grid position. Its projection error is below 0.71, so it crosses
    # that guide alone since 0.91*(radius+1)+0.71 < 39*radius/40.
    rules = []
    for u, v in ((a, b), (-a, b), (b, a), (-b, a), (1, 1), (-1, 1)):
        center = u*cx + v*cy
        above = radius - rng.randint(0, radius//40)
        below = radius - rng.randint(0, radius//40)
        if v == 1:
            # The diagonal normal has length sqrt(2). The projection
            # is integral, so rounding the allowed distance down is exact.
            above, below = isqrt(2*above*above), isqrt(2*below*below)
        else:
            above *= length
            below *= length
        rules.append((u, v, center+above))
        rules.append((-u, -v, below-center))

    # A 16 by 9 crop in tile units, scaled for the preview resolution.
    scale = rng.randint(4, 8)
    w, h = 16*scale, 9*scale
    hold = rng.randint(8, 24)
    # (w+x)(h+y)(hold+x+y)
    cost = (w*h*hold, h*(w+hold), w*(h+hold), h, w+h+hold, w,
            0, 1, 1, 0)
    return width, height, tuple(rules), cost


def direct(width, height, rules, c):
    """Render the cost of each permitted move once."""
    if not width or not height:
        return 0
    a, b, _ = rules[0]
    # Each pair bounds one projection, in order ax+by, -ax+by,
    # bx+ay, -bx+ay, x+y and -x+y.
    lo1, hi1 = -rules[1][2], rules[0][2]
    lo2, hi2 = -rules[3][2], rules[2][2]
    lo3, hi3 = -rules[5][2], rules[4][2]
    lo4, hi4 = -rules[7][2], rules[6][2]
    lo5, hi5 = -rules[9][2], rules[8][2]
    lo6, hi6 = -rules[11][2], rules[10][2]
    w, h = c[5], c[3]
    hold = c[4]-w-h

    # The first two projections differ by 2ax. Skip distant columns.
    first = max(0, -((hi2-lo1)//(2*a)))
    last = min(width-1, (hi1-lo2)//(2*a))
    total = 0
    for i in range(width):
        x = first+i
        if x > last:
            break
        ax, bx = a*x, b*x
        # Intersect all six strips once per column, rounding inwards.
        low = max(0, lo5-x, lo6+x, (max(lo1-ax, lo2+ax)+b-1)//b,
                  (max(lo3-bx, lo4+bx)+a-1)//a)
        high = min(height-1, hi5-x, hi6+x, min(hi1-ax, hi2+ax)//b,
                   min(hi3-bx, hi4+bx)//a)
        span = high-low
        if span < 0:
            continue
        columns, rows, frames = w+x, h+low, hold+x+low
        for j in range(height):
            if j > span:
                break
            total += columns*(rows+j)*(frames+j)
    return total

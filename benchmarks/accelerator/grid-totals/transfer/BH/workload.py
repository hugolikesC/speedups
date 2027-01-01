"""Count visibility checks in a synthetic dashboard scroll test.

The endpoint (x, y) is an offset from the home view in whole columns and
rows. For each endpoint near a saved bookmark, replay both routes from
home, across then down and down then across. Each replay starts fresh and
counts its initial frame as well as a frame after every single cell step.

A simple dashboard keeps the rectangular block from the origin through
the current viewport in memory. At each frame it checks every retained
cell against the viewport on both axes. The result counts those axis
checks over both replays for all endpoints inside the bookmark mask.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    cols = rng.randint(6, 24)
    rows = rng.randint(8, 36)
    cx = max(0, width - 1) * rng.randint(46, 54) // 100
    cy = max(0, height - 1) * rng.randint(46, 54) // 100
    radius = min(width, height) * rng.randint(32, 42) // 100

    # Twelve tangent lines approximate a circular neighborhood in cells.
    # For normal (u,v) the exact integer offset is floor(radius*norm).
    # The fine tilt uses an odd component against a power of two.
    a = 1 << 21
    b = rng.randrange(500001, 625000, 2)
    reach = isqrt((a*a + b*b) * radius*radius)
    diagonal = isqrt(2 * radius*radius)
    # On squares of side at least 128 the mask contains the centred
    # square of half-width radius//2 and fits in the diagonal diamond.
    # Each face matters. Round the point two cells past its tangency
    # to the nearest cell. Other normals are over 26 degrees away, so
    # their projections are at most 0.90*(radius+2)+0.71 < radius.
    rules = []
    for u, v, limit in ((a, b, reach), (b, a, reach), (1, 1, diagonal)):
        for dx, dy in ((u, v), (u, -v), (-u, v), (-u, -v)):
            rules.append((dx, dy, limit + dx*cx + dy*cy))

    # Across first costs rows*(x+1)*(2*cols+x) checks on the first leg
    # and (cols+x)*y*(2*rows+y+1) more on the second. Exchange axes for
    # the other route. Both orders together give the two mixed cubics.
    c = (4*cols*rows, 2*rows*(2*cols+1), 2*cols*(2*rows+1),
         2*rows, 2*(cols+rows+1), 2*cols, 0, 1, 1, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Check every column against the three symmetric pairs of slopes."""
    if not width or not height:
        return 0
    # Recover the bookmark by subtracting reflected limits. Together the
    # four signs of each normal bound u*abs(x-cx) + v*abs(y-cy).
    a, b, upper = rules[0]
    cx = (upper - rules[2][2]) // (2*a)
    cy = (upper - rules[1][2]) // (2*b)
    reach = upper - a*cx - b*cy
    diagonal = rules[8][2] - cx - cy
    base, east, south, xx, xy, yy, _, xxy, xyy, _ = c
    checks = 0
    for x in range(width):
        dx = abs(x-cx)
        span = min((reach - a*dx)//b, (reach - b*dx)//a, diagonal - dx)
        if span < 0:
            continue
        lo, hi = cy - span, cy + span
        fixed = base + x*(east + x*xx)
        linear = south + x*(xy + x*xxy)
        quadratic = yy + x*xyy
        for y in range(height):
            if y > hi:
                break
            if y >= lo:
                checks += fixed + y*(linear + y*quadratic)
    return checks

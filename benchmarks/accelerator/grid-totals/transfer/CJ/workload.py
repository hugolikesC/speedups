"""Count animation ticks to test candidate card deck layouts.

A game editor fills a rectangle of slots from the upper left, reserving
the last slot for the draw pile. A layout with x+1 columns and y+1 rows
places the pile at (x,y). The centre of that slot must land inside the
table theme's twelve-sided drop zone. The grid uses square slot pitches.

For each accepted layout a controller test visits every slot once from
the upper left, previews a card, then returns home. It counts horizontal
and vertical focus animations and a fixed preview time for each visit.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    cx = max(0, width-1) * rng.randint(46, 54) // 100
    cy = max(0, height-1) * rng.randint(46, 54) // 100

    # Store the distances to the sides and the unit normals at 15, 45
    # and 75 degrees in the same fixed-point scale of ten million.
    # A zone of radius r contains a square of half-side 0.70r and fits
    # in one of half-side 1.04r, leaving some room to move the centre.
    radius = min(width, height) * rng.randint(31, 41) * 100_000
    wide, narrow, diagonal = 9_659_258, 2_588_190, 7_071_068
    rules = []
    for u, v in ((wide, narrow), (diagonal, diagonal), (narrow, wide)):
        along = u*cx + v*cy
        across = u*cx - v*cy
        rules.extend(((u, v, radius+along), (-u, -v, radius-along),
                      (u, -v, radius+across), (-u, v, radius-across)))

    preview = rng.randint(10, 24)
    horizontal = rng.randint(2, 5)
    vertical = rng.randint(3, 7)
    # The average column and row indices are x/2 and y/2. Going back
    # doubles both distances. Expand the product of the number of slots
    # and the average visit cost, preview + horizontal*x + vertical*y.
    c = (preview, preview+horizontal, preview+vertical, horizontal,
         preview+horizontal+vertical, vertical, 0, horizontal, vertical, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    if not width or not height:
        return 0
    wide, narrow, a = rules[0]
    b, d = rules[1][2], rules[2][2]
    radius = (a+b)//2
    cx = (d-b)//(2*wide)
    cy = (a-d)//(2*narrow)
    diagonal_limit = radius//rules[4][0]
    reach = radius//wide
    preview, horizontal, vertical = c[0], c[7], c[8]

    # The four signs of each normal give one bound in absolute distances.
    # Intersect the three bounds once per column. Slicing ranges skips
    # the margins without allocating lists of slots.
    total = 0
    for x in range(width)[max(0, cx-reach):cx+reach+1]:
        dx = abs(x-cx)
        dy = min((radius-wide*dx)//narrow, diagonal_limit-dx,
                 (radius-narrow*dx)//wide)
        fixed = preview + horizontal*x
        columns = x+1
        for y in range(height)[max(0, cy-dy):cy+dy+1]:
            total += columns*(y+1)*(fixed+vertical*y)
    return total

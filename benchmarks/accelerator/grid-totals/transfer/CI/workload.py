"""Count logo placements on festival banners that fit four guide layouts.

Each banner is W = x+1 cells wide and H = y+1 cells tall. A designer
previews it tilted in four different frames. All projected widths must
fit the frames and both extreme tilts must fill a minimum span. Banners
range from square to five times as wide as tall.

Each design puts a festival emblem in one cell and a distinct sponsor
mark in another cell in the same row or column. Count all ordered pairs
of cells for each available horizontal or vertical artwork variant.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    # The frame template scales with the available canvas, up to three
    # cells of span per row. Both stops use ten-millionths of a cell.
    span = min(width, 3*height)
    minimum = span*rng.randint(28, 42)*100_000
    maximum = span*rng.randint(84, 94)*100_000

    # The four templates use fixed-point horizontal projections for tilts
    # of 15, 24, 33 and 42 degrees. These integers define the exact rules.
    tilts = ((9_659_258, 2_588_190), (9_135_455, 4_067_366),
             (8_386_706, 5_446_390), (7_431_448, 6_691_306))
    rules = [(1, -5, 4), (-1, 1, 0)]
    for u, v in tilts:
        rules.append((u, v, maximum-u-v))
    for u, v in (tilts[0], tilts[-1]):
        rules.append((-u, -v, u+v-minimum))

    # On an n by n canvas all sizes with 45% to 72% of n in width
    # and 16% to 42% in height pass even the tightest stops. The rule
    # W >= H excludes the entire taller half of the square.
    horizontal = rng.randint(1, 4)
    vertical = rng.randint(1, 3)
    # Each of W*H choices for the emblem leaves x partners in its row
    # and y in its column, giving W*H*(horizontal*x + vertical*y).
    c = (0, horizontal, vertical, horizontal, horizontal+vertical,
         vertical, 0, horizontal, vertical, 0)
    return width, height, tuple(rules), c


def direct(width, height, rules, c):
    """Test each width against frame limits and visit qualifying heights."""
    if not width or not height:
        return 0
    ((_, neg_ratio, _), _, (u0, v0, top0), (u1, v1, top1),
     (u2, v2, top2), (u3, v3, top3), (_, _, neg0), (_, _, neg3)) = rules
    ratio = -neg_ratio
    horizontal, vertical = c[1], c[2]
    total = 0
    for x in range(width):
        p0, p3 = u0*x, u3*x
        limit = min(height-1, (top0-p0)//v0, (top1-u1*x)//v1,
                    (top2-u2*x)//v2, (top3-p3)//v3)
        # ceil(W/ratio)-1 is x//ratio. Once this exceeds the decreasing
        # frame limits, no wider banner can fit.
        narrowest = x//ratio
        if narrowest > limit:
            break
        low = max(narrowest, -((p0+neg0)//v0), -((p3+neg3)//v3))
        high = min(x, limit)
        if high < low:
            continue
        row = (x+1)*horizontal*x
        column = (x+1)*vertical
        for y in range(height):
            if y > high:
                break
            if y >= low:
                total += (y+1)*(row+column*y)
    return total

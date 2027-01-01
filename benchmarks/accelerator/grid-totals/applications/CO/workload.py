"""Estimate scan distortion across the marks of a signed paper plot.

The plot's origin maps to image column cx and row cy. Its axes point
right and up. A scanner counts columns and rows from the upper left,
so the mark at pixel (x, y) represents X = x-cx and Y = cy-y in grid
steps. Print the marks within |X| + |Y| <= radius. Two slanted margins
at the positive axis tips reserve space for the axis labels.

The simulated scan is anchored at the top-left pixel. Independent axis
stretch and horizontal shear shift each mark by (sx*x + shear*y, sy*y)
in thousandths of a pixel. The result is the sum of squared displacement
in those units over all printed marks. A negative shear can partially
cancel the horizontal stretch.
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    cx, cy = width//2, height//2
    # Use 78 to 96 percent of the mean half-span. The two label stops
    # cut off the tips at X = right/2 and Y = top/2 on their axes.
    radius = (cx+cy)*rng.randint(78, 96)//200
    right = radius*rng.randint(120, 170)//100
    top = radius*rng.randint(120, 170)//100

    # Translate the four sides of the diamond and the label margins
    # 2X+Y <= right, -X+2Y <= top into image coordinates.
    rules = ((1, -1, radius+cx-cy), (-1, 1, radius-cx+cy),
             (1, 1, radius+cx+cy), (-1, -1, radius-cx-cy),
             (2, -1, right+2*cx-cy), (-1, -2, top-cx-2*cy))
    sx = rng.randint(1, 7)
    sy = rng.randint(1, 5)
    shear = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    cost = (0, 0, 0, sx*sx, 2*sx*shear, sy*sy+shear*shear, 0, 0, 0, 0)
    return width, height, rules, cost


def direct(width, height, rules, c):
    """Check each image row against the plot margins for its column."""
    if not width or not height:
        return 0
    diff_max, diff_min = rules[0][2], -rules[1][2]
    sum_max, sum_min = rules[2][2], -rules[3][2]
    right, top = rules[4][2], rules[5][2]
    xx, xy, yy = c[3:6]
    score = 0
    for x in range(width):
        # Signed ceiling for the last margin is -floor((top+x)/2).
        first = max(x-diff_max, sum_min-x, 2*x-right, -((top+x)//2))
        last = min(x-diff_min, sum_max-x)
        base, cross = xx*x*x, xy*x
        for y in range(height):
            if first <= y <= last:
                score += base + y*(cross + yy*y)
    return score

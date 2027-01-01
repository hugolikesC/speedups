"""Choose one postmark offset for a family of six illustrated postcards.

The artwork on each card leaves a diagonal strip clear for the postmark.
The guides already allow for its footprint. A common placement must fit
all six strips. The grid gives the available horizontal and vertical
offsets in pixels from the original mark at (0, 0).

For every possible placement the proofing tool draws the initial frame,
then nudges the mark one pixel at a time horizontally and then vertically.
Each frame keeps a faint copy at the origin. The tool renders the smallest
rectangle containing both copies. Count all pixels rendered for the six
cards across the feasible placements, with a fresh proof for each one.
"""

from math import isqrt
from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    dx = max(0, width-1)
    dy = max(0, height-1)
    cx = (rng.randint(46, 54)*dx + 50)//100
    cy = (rng.randint(46, 54)*dy + 50)//100

    # Five layouts have simple artwork slopes. A scanned diagonal is
    # stored with 20 fractional bits. Its odd numerator keeps every bit.
    scale = 1 << 20
    tilt = scale + 2*rng.randint(-20000, 20000) + 1
    normals = ((4, 1), (tilt, scale), (1, 4), (-1, 4), (-1, 1), (-4, 1))
    guides = []
    for u, v in normals:
        # Scale clearance to the projected radius of an ellipse whose
        # two radii are percentages of the available travel. Allow the
        # two sides different clearances around the design point.
        centre = u*cx + v*cy
        length2 = (u*dx)**2 + (v*dy)**2
        above = isqrt(rng.randint(35, 37)**2 * length2)//100
        below = isqrt(rng.randint(35, 37)**2 * length2)//100
        guides.append((u, v, centre+above))
        guides.append((-u, -v, below-centre))

    # On a square of span s, every strip contains all pixels within
    # 0.35s of the centre. The four steep and shallow strips bound each axis
    # within 0.37*sqrt(17)*s/4 of the centre. Each side matters for
    # s >= 127. Round a point 0.38s out along its unit normal to the
    # nearest pixel. Rounding moves it by less than 0.71 pixels, and
    # the other normals are at least 28 degrees away, so only that side
    # excludes it.

    w = rng.randint(32, 96)
    h = rng.randint(12, 34)
    # Six copies of the rectangles (w+i)*h for 0<=i<=x followed by
    # (w+x)*(h+j) for 1<=j<=y. The full horizontal offset persists
    # throughout the vertical moves, giving the x*y² term.
    cost = (6*w*h, 3*h*(2*w+1), 3*w*(2*h+1), 3*h, 3*(2*h+1), 3*w,
            0, 0, 3, 0)
    return width, height, tuple(guides), cost


def direct(width, height, rules, c):
    """Count proof pixels by testing each column against all six strips."""
    if not width or not height:
        return 0
    w, h = c[5]//3, c[3]//3
    twice_height_plus_one = 2*h + 1
    strips = tuple((u, v, -opposite[2], cap)
                   for (u, v, cap), opposite in zip(rules[::2], rules[1::2]))
    total = 0
    for x in range(width):
        bottom, top = 0, height-1
        for u, v, low, high in strips:
            # Each card requires low <= u*x+v*y <= high with v positive.
            shift = u*x
            first = (low-shift+v-1)//v
            last = (high-shift)//v
            if first > bottom:
                bottom = first
            if last < top:
                top = last
            if bottom > top:
                break
        if bottom > top:
            continue
        horizontal = 3*h*(x+1)*(2*w+x)
        span = 3*(w+x)
        for y in range(height):
            if y > top:
                break
            if y >= bottom:
                total += horizontal + span*y*(twice_height_plus_one+y)
    return total

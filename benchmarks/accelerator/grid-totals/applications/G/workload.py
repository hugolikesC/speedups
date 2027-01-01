"""Score alternative crop origins on a diagonally lit virtual studio set.

A contact sheet includes every fully lit placement of a fixed crop.
Its top-left corner can move x pixels right and y pixels down from a
reference framing at (0, 0) made before the lighting changed. Width and
height count possible origins. The crop extent has already been allowed
for by moving the edges of the light footprint inward.

The light has a rectangular footprint with perpendicular directions
(p, q) along the brightness gradient and (-q, p) along a contour.
Four adjustable edges exclude margins of 20 to 30 percent of the
available span in each projection. Round each margin down to a whole
projection unit and allow points on the edges. A very small grid can
miss the lit region entirely.

Sum squared framing shifts over the contact sheet, weighting motion
across contours more heavily. Dot products omit the common divisor
sqrt(p²+q²), so the score is in squared pixels scaled by p²+q².
"""

from random import Random


def generate(seed, width, height):
    rng = Random(seed)
    p, q = rng.choice(((3, 4), (4, 3), (5, 12), (12, 5),
                       (8, 15), (15, 8), (7, 24), (24, 7)))
    xmax = max(0, width - 1)
    ymax = max(0, height - 1)

    # Across ranges from zero to p*xmax + q*ymax. Along ranges from
    # -q*xmax to p*ymax. Set the four inclusive stops independently.
    across = p*xmax + q*ymax
    along = q*xmax + p*ymax
    near = across*rng.randint(20, 30)//100
    far = across - across*rng.randint(20, 30)//100
    low = -q*xmax + along*rng.randint(20, 30)//100
    high = p*ymax - along*rng.randint(20, 30)//100
    rules = ((p, q, far), (-p, -q, -near),
             (-q, p, high), (q, -p, -low))

    # weight*(p*x+q*y)² + (p*y-q*x)²
    weight = rng.randint(2, 6)
    xx = weight*p*p + q*q
    xy = 2*(weight-1)*p*q
    yy = weight*q*q + p*p
    return width, height, rules, (0, 0, 0, xx, xy, yy, 0, 0, 0, 0)


def direct(width, height, rules, c):
    """Walk each column, advancing the two projections one pixel at a time."""
    if not width or not height:
        return 0
    p, q, far = rules[0]
    near = -rules[1][2]
    high, low = rules[2][2], -rules[3][2]
    xx, xy, yy = c[3:6]
    score = 0
    for x in range(width):
        across, along = p*x, -q*x
        base, slope = xx*x*x, xy*x
        for y in range(height):
            if near <= across <= far and low <= along <= high:
                score += base + y*(slope + yy*y)
            across += q
            along += p
    return score

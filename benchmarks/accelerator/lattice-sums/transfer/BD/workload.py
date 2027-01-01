"""Score a sloping graphic edge where two rasterizers disagree on the row.

At integer column x the intended edge height is (origin - tilt*x)/256 pixels
relative to a guide. The export and preview use opposite small offsets and
opposite errors in their vertical advance. Their continuous midpoint is the
intended edge. Both heights decrease, crossing when the offsets run out.

Both rasterizers round down to the containing pixel row, including below the
guide. Where the rows differ, measure the distance from the exported pixel
centre to the intended edge in units of 1/256 pixel. Sum the squares of
these distances to prioritize disputed parts of the outline for retouching.
Matching rows make no contribution. Very long outlines are synthetic.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    tilt = rng.randrange(99, 158, 2)
    origin = rng.randint(-256, 256)
    offset = rng.randint(28, 47)
    drift = rng.randrange(11, 36, 2)

    # The coordinates have 24 fractional bits. An odd drift makes both
    # rate numerators odd, so each fractional phase repeats after 2**24
    # columns. The continuous order reverses at x = offset*unit/drift.
    unit = 1 << 16
    scale = 256 * unit
    export = (-tilt*unit - drift, (origin+offset)*unit, scale)
    preview = (-tilt*unit + drift, (origin-offset)*unit, scale)

    # Odd tilt visits every nominal phase in 256 columns. During columns
    # 1..256 the offset shrinks by less than one nominal unit. Disagreements
    # occupy 2*offset-1 consecutive phases around zero. The step in either
    # direction is at least 99, so all those disagreements are isolated.
    bias = 128 - origin
    # Square the signed displacement 256*y + tilt*x + bias.
    penalty = (bias*bias, 2*bias*tilt, 512*bias, tilt*tilt, 512*tilt,
               256*256, 0, 0, 0, 0)
    return n, export, "!=", preview, penalty, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Recover the guide from the two lines and inspect each column."""
    a, b, d = left
    p, q, r = right
    # Both denominators are equal. Express their midpoint on the 1/256 grid.
    pair_unit = 2 * (d // 256)
    height = (b+q) // pair_unit
    step = (a+p) // pair_unit
    score = 0
    for x in range(n):
        exported = (a*x+b) // d
        previewed = (p*x+q) // r
        if exported != previewed:
            distance = 256*exported + 128 - height
            score += distance*distance
        height += step
    return score

"""Locate alignment warnings on two vertical guides in a tiled mockup.

Each guide carries ticks about four pixels apart. Tick zero on one guide
sits above tick zero on the other. Slightly different vertical scales
reverse that order farther along the guides. The index x counts ticks
in the same direction on both guides, either up or down. Coordinates
increase down the canvas. One pixel contains 2**20 subpixels and each
tile row spans 16 pixels. Floor division assigns a tick on a boundary
to the row below, even above the origin.

For each pair the editor draws a marker at the center of reference row y.
It draws a larger marker if the second tick falls in a different row z.
The score is the vertical first moment of the markers for centering the
preview. A marker of area m contributes m times its signed center height
in half-row units, or m*(2*y+1). Dividing by total marker area would give
the centroid. This synthetic task returns just the moment.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pixel = 1 << 20
    tile = 16 * pixel
    # An odd subpixel step has a full tile period against a power of two.
    # The reference pitch differs from four pixels by less than 1/16 px.
    jitter = rng.randrange(1 - pixel//16, pixel//16, 2)
    pitch = rng.choice((-1, 1)) * (4*pixel + jitter)
    start = rng.randint(-3*tile, 3*tile)
    side = rng.choice((-1, 1))
    gap = rng.randint(9*pixel//2, 11*pixel//2)
    drift = rng.randint(32, 48)
    left = (pitch, start, tile)
    right = (pitch + side*drift, start - side*gap, tile)

    # The initial gap closes at gap/drift ticks. Over the first 1000 ticks
    # it stays between 4.45 and 5.5 pixels. In any four reference ticks the
    # largest gap around the 16-pixel phase circle is at most 4 + 3/16.
    # Hence each block visits both a fixed strip that straddles a boundary
    # and a fixed strip that stays within a row, whichever guide leads.
    small = rng.randint(1, 3)
    large = rng.randint(5, 12)
    yes = (large, 0, 2*large, 0, 0, 0, 0, 0, 0, 0)
    no = (small, 0, 2*small, 0, 0, 0, 0, 0, 0, 0)
    return n, left, "!=", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Place one marker for each pair of ticks in layout order."""
    assert rel == "!="
    pitch, start, height = left
    other_pitch, other_start, other_height = right
    warning, ordinary = yes[0], no[0]
    moment = 0
    for x in range(n):
        row = (start + pitch*x) // height
        other = (other_start + other_pitch*x) // other_height
        area = warning if row != other else ordinary
        moment += area * (2*row + 1)
    return moment

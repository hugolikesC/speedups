"""Score registration flags on a synthetic strip of labels.

A line scanner reports the cell containing each label's leading mark.
Cells are 0.2 mm wide and numbered from a fixed origin on the guide.
Both the strip and a slightly stretched template specify mark positions
in units of 2**-24 cells. The scanner rounds down, so a mark just left
of the origin belongs to cell -1. Flag a label when the cells disagree.

The drawing specifies a pitch P in quarter cells, with mark x at P*x.
The center of observed cell y is 4*y+2 in those units. Each flag calls
for its own inspection from the leader through label x. Score each of
the x+1 labels traversed at one point plus the flagged mark's squared
deviation from the drawing. Agreed cells require no inspection.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((381, 383, 501, 503, 625, 627))
    unit = 1 << 24
    # Both pitches are odd in fixed-point units. Their fractional
    # phases each have period 2**24. The template starts 16 to 40
    # sixty-fourths of a cell behind the strip and advances 56 to 88
    # units farther per label. The two lines cross between labels
    # 47,662 and 187,246, depending on the initial gap and stretch.
    drift = rng.choice((-1, 1)) * rng.randrange(469, 1102, 2)
    step = pitch * (unit // 4) + drift
    stretch = 2 * rng.randint(28, 44)
    left = (step, rng.randint(8, 20) * (unit // 64), unit)
    right = (step + stretch, -rng.randint(8, 20) * (unit // 64), unit)

    # During the first thousand labels each mark remains on its own
    # side of the drawing within half a cell (drift below 0.072 cell).
    # Every fourth ideal mark is on a boundary and two labels later
    # it is at a cell center. These positions force flags and matches.
    # Expand (x+1) * (1 + (4*y+2-pitch*x)**2) on flagged labels.
    square = pitch * pitch
    flagged = (5, 5 - 4*pitch, 16, square - 4*pitch, 16 - 8*pitch,
               16, square, -8*pitch, 16, 0)
    return n, left, "!=", right, flagged, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Compare the two observed cells and score each inspection."""
    a, b, d = left
    p, q, r = right
    # Round the strip pitch to the nearest quarter cell to recover P.
    pitch = (4*a + d//2) // d
    score = 0
    for x in range(n):
        observed = (a*x + b) // d
        expected = (p*x + q) // r
        if observed != expected:
            deviation = 4*observed + 2 - pitch*x
            score += (x + 1) * (1 + deviation*deviation)
    return score

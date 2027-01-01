"""Score horizontal placement of minor grid lines in two chart renderers.

The chart divides each major interval into 25 equal gaps. The reference
draws a line in the pixel column containing its exact position, rounding
down. The preview stores both origin and pitch rounded down to multiples
of 2**-18 pixels. It steps by that pitch and rounds to the nearest column,
breaking ties toward the right. The preview's initial half-pixel rounding
allowance is gradually overtaken by its accumulated pitch error.

Only lines drawn in different columns need review. Each costs one point
plus the cube of the distance from the exact position to the reference
column's left edge, measured in 25ths of a pixel. This synthetic score
prioritizes large placement errors while still counting a disagreement
at an exact pixel boundary.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    width = rng.choice((42, 43, 44, 67, 68, 69))
    phase = rng.randrange(25)
    unit = 1 << 18
    left = (width, phase, 25)
    right = (width * unit // 25, phase * unit // 25 + unit // 2, unit)

    # The six widths leave remainders 23, 17 or 11 when multiplied by
    # unit and divided by 25. Thus the preview step is odd and the joint
    # period is 25*unit. In the first 1,000 lines the drift is below
    # 0.004 pixels, less than the 0.02 gap to a half pixel. Each 25 lines
    # visit every residue once, with discrepancies at residues 13..24.

    # Expand 1 + (width*x + phase - 25*y)**3 in the requested order.
    w, b = width, phase
    cost = (1 + b**3, 3*w*b*b, -75*b*b,
            3*w*w*b, -150*w*b, 1875*b,
            w**3, -75*w*w, 1875*w, -15625)
    return n, left, "!=", right, cost, (0,) * 10


def direct(n, left, rel, right, yes, no):
    """Step the two chart coordinates in their own integer units."""
    width, position, divisions = left
    pitch, preview, unit = right
    score = 0
    for _ in range(n):
        column = position // divisions
        if column != preview // unit:
            distance = position - column * divisions
            score += 1 + distance * distance * distance
        position += width
        preview += pitch
    return score

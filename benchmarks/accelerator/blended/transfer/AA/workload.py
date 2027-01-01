"""Score a proposed series of saw positions on a patterned board.

Positions in millimetres run from right to left across a marked origin.
Each pattern repeat has a trim mark. The two halves of the design mirror
each other. Some designs have a central band with centred marks instead.
The repeat index is signed, with repeat zero starting at the origin.

The score sums squared distances to the mark in each position's own
repeat. A consecutive run of visible edges carries extra weight. This
synthetic layout study extrapolates the pattern beyond a physical board.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((120, 144, 160, 180, 192))
    spacing = rng.randint(36, 84)
    # One layout lands on the origin, another crosses between two positions.
    phase = rng.choice((0, rng.randrange(1, spacing)))
    start = rng.randint(20, 38) * spacing + phase

    inset = rng.randint(pitch // 5, 2 * pitch // 5)
    mark = ("if", "y", "<", 0, 1, 0, pitch - inset, inset)
    if rng.randrange(2):
        half_band = rng.randint(1, 2)
        mark = ("if", "y", "<=", 1, 0, -half_band**2, pitch // 2, mark)

    # Visible edges include both endpoints of a run around the centre cut.
    centre = rng.randint(6, 15)
    radius = rng.randint(1, 4)
    weight = ("if", "x", "<=", 1, -2*centre, centre**2 - radius**2,
              rng.randint(2, 5), 1)
    position = ("-", start, ("*", spacing, "x"))
    local = ("-", position, ("*", pitch, "y"))
    error = ("-", local, mark)
    return n, -spacing, start, pitch, ("*", weight, ("*", error, error))


def direct(n, a, b, d, expr):
    """Walk the layout and locate the marked point in each repeat."""
    _, weights, (_, error, _) = expr
    centre = -weights[4] // 2
    radius = isqrt(centre**2 - weights[5])
    priority = weights[6]
    marks = error[2]
    half_band = -1
    if marks[2] == "<=":
        half_band = isqrt(-marks[5])
        marks = marks[7]
    left, right = marks[6:]

    score = 0
    position = b
    for cut in range(n):
        repeat, offset = divmod(position, d)
        if abs(repeat) <= half_band:
            target = d // 2
        elif repeat < 0:
            target = left
        else:
            target = right
        miss = offset - target
        weight = priority if abs(cut - centre) <= radius else 1
        score += weight * miss * miss
        position += a
    return score

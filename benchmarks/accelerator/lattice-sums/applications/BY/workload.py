"""Score a virtual camera's height readout during a steady descent.

Two markers on the carriage travel down one column of a contour display.
The lower marker is the camera datum. The upper marker is preferred when
visible, but the renderer draws the lower marker last, hiding the upper
one if both occupy the same row. A row spans 4, 6, 8 or 10 mm. The row
index is height divided by row spacing, floored even below zero.

Every frame uses the centre of the selected row. Subtracting the known
marker separation from an upper reading estimates the same camera datum.
The score sums squared errors against the unrounded lower trajectory.
Lengths are integer tenths of a millimetre, so 100 score units equal one
square millimetre of accumulated error. Long schedules extrapolate the
synthetic descent across an unbounded signed grid.
"""

from random import Random


def _error(drop, spacing, bias):
    # Expand (drop*x + spacing*y + bias)**2 in the specified order.
    return (bias*bias, 2*drop*bias, 2*spacing*bias,
            drop*drop, 2*drop*spacing, spacing*spacing, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    spacing = rng.choice((40, 60, 80, 100))
    drop = rng.choice((7, 11, 13, 17, 19, 23, 29))
    start = rng.randint(300, 900)
    gap = rng.randint(spacing // 4, 3 * spacing // 4)

    # Each drop is coprime to every spacing. A full period visits each
    # residue once, separating the markers on exactly gap frames.
    # In 1000 frames there are at least ten complete periods. Each has
    # at least ten frames of each kind and at least one internal switch.
    lower = (-drop, start, spacing)
    upper = (-drop, start + gap, spacing)
    centre = spacing // 2 - start
    # If visible, the upper marker must be in y+1 since gap < spacing.
    clear = _error(drop, spacing, centre + spacing - gap)
    hidden = _error(drop, spacing, centre)
    return n, lower, "<", upper, clear, hidden


def direct(n, left, rel, right, yes, no):
    """Measure each frame's signed error within its lower contour row."""
    if rel != "<":
        raise ValueError("The upper marker is visible when its row is higher")
    a, b, d = left
    p, q, r = right
    if a != p or d != r:
        raise ValueError("Both markers share one carriage and grid")

    # The y coefficient is twice the spacing times the constant bias.
    # Express both estimates relative to the bottom of the lower row.
    visible = b + yes[2] // (2*d)
    covered = b + no[2] // (2*d)
    split = d - (q - b)
    score = 0
    for x in range(n):
        offset = (a*x + b) % d
        error = (visible if offset >= split else covered) - offset
        score += error * error
    return score

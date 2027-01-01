"""Estimate the sample count for a synthetic stage lighting preview.

At frame x a bank of light bands reaches west from column zero to y.
Its edge and a reference mark z start west of zero and move west together.
In thousandths of a cell the mark is at origin - speed*x/fps, where speed
is in thousandths per second. The edge is a fixed lead farther west.
Divide each position by 1000 and round down once to the western grid line.
For example, -1.2 cells snaps to column -2.

The renderer samples a box of haze. Each column of reach adds a row and a
slice to the beam spread. The aperture also opens one slice per frame.
With w = -y columns, a face has (height + w) * (depth + x + w) cells.
When the bands reach one column west of the mark, a spill check samples
the box more densely and takes extra samples on its exposed west face.
This model has no clipping at the walls of a physical stage.
"""

from random import Random


def _cost(height, depth, volume_samples, face_samples):
    # Expand (f - s*y) * (height - y) * (depth + x - y).
    h, d, s, f = height, depth, volume_samples, face_samples
    return (f*h*d, f*h, -f*(h+d)-s*h*d,
            0, -f-s*h, f+s*(h+d),
            0, 0, s, -s)


def generate(seed, n):
    rng = Random(seed)
    fps = rng.choice((24, 25, 30, 48, 50, 60))
    divisor = 1000 * fps
    speed = rng.randint(divisor // 4, divisor // 3)
    origin = -rng.randint(500, 14000)
    lead = rng.randint(375, 625)

    # The snapped edge is ahead if and only if the mark's fraction is below
    # lead/1000. Each of the two phase intervals spans 3/8 to 5/8 cell.
    # A step of 1/4 to 1/3 cell cannot skip either interval and leaves
    # it within three steps, so each run has at most three frames.
    left = (-speed, (origin - lead) * fps, divisor)
    right = (-speed, origin * fps, divisor)

    height = rng.randint(2, 16)
    depth = rng.randint(1, 8)
    base = rng.choice((1, 2, 4))
    fine = base * rng.choice((2, 3, 4))
    edge = rng.randint(1, 8)
    yes = _cost(height, depth, fine, edge)
    no = _cost(height, depth, base, 0)
    return n, left, "<", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Count samples frame by frame using the dimensions of the preview."""
    if rel != "<":
        raise ValueError("expected a westward spill check")
    a, b, d = left
    p, q, r = right

    # The ordinary pass has no face charge. Its xy², xy and y² terms
    # give the base rate, -base*height and base*(height+depth).
    base = no[8]
    height = -no[4] // base
    depth = no[5] // base - height
    fine = yes[8]
    edge = yes[1] // height

    total = 0
    for x in range(n):
        west = (a*x + b) // d
        mark = (p*x + q) // r
        width = -west
        area = (height + width) * (depth + x + width)
        if west < mark:
            total += area * (fine * width + edge)
        else:
            total += area * base * width
    return total

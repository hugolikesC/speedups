"""Score a plotter proof that prints a row of evenly spaced horizontal marks.

Positions are integer grid ticks. Each tile has a registration mark at its
center. A small rotation about that mark displaces the printed line end
vertically in proportion to its horizontal distance from the center. Our
synthetic score sums those squared distances in ticks squared, with a
higher weight for moves that require registration in two tiles.

Move x starts at origin + pitch*x and ends span ticks farther right.
Floor division by the tile width gives the start tile y and end tile z,
including for negative coordinates. A point on a seam belongs to the
tile to its right. Since span is less than one tile, z is y or y+1.
"""

from random import Random


def _score(pitch, offset, width, weight):
    # Expand weight * (pitch*x + offset - width*y)**2.
    return (weight * offset * offset,
            2 * weight * pitch * offset, -2 * weight * width * offset,
            weight * pitch * pitch, -2 * weight * pitch * width,
            weight * width * width, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    width = 1 << rng.randrange(5, 9)
    origin = rng.randrange(-width // 2, width // 2)
    pitch = rng.randrange(3 * width // 8 + 1, 5 * width // 8, 2)
    span = rng.randint(width // 8, width // 3)
    ordinary = rng.randint(1, 2)
    seam = rng.randint(ordinary + 1, 4)

    # Odd pitch visits every slot in a power-of-two tile. Exactly span
    # starts per cycle cross a seam. Both pitch and width - pitch exceed
    # span, so two successive moves cannot both cross.
    left = (pitch, origin, width)
    right = (pitch, origin + span, width)
    offset = origin + span - width // 2
    # Both absolute offsets are at most 15*width/8 <= 480. Hence even
    # the linear y coefficient fits within 2*4*256*480 = 983,040.
    yes = _score(pitch, offset - width, width, seam)
    no = _score(pitch, offset, width, ordinary)
    return n, left, "!=", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Track each move within its tile and measure from the end tile's center."""
    pitch, origin, width = left
    span = right[1] - origin
    center = width // 2
    # In each polynomial the y² coefficient is weight times width².
    seam = yes[5] // (width * width)
    ordinary = no[5] // (width * width)
    start = origin % width
    total = 0
    for _ in range(n):
        end = start + span
        if end >= width:
            error = end - width - center
            total += seam * error * error
        else:
            error = end - center
            total += ordinary * error * error
        start = (start + pitch) % width
    return total

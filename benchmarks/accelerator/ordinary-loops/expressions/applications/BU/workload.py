"""Quote temporary screen installation along a straight roadworks project.

A nearby outdoor theatre pays for each section whose midpoint is within
an agreed radius of the stage. The stage lies a perpendicular setback
from the road at the theatre's marked distance along it. Distances are
in metres. The quote in cents includes installation and a separate round
trip from the start of the road to each selected midpoint.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    spacing = rng.choice((4, 6, 8, 10))
    first = spacing // 2
    length = n * spacing
    mark = rng.randrange(max(1, length))
    radius = min(rng.randint(100, 250), max(spacing, length // 5))
    setback = rng.randint(1, radius // 2)
    install = spacing * rng.randint(450, 900)
    per_metre = rng.randint(1, 4)
    return first, length, spacing, mark, setback, radius, install, per_metre


def total(first, length, spacing, mark, setback, radius, install, per_metre):
    return sum(
        install + 2 * point * per_metre
        for point in range(first, length, spacing)
        if (point - mark) ** 2 + setback ** 2 <= radius ** 2
    )


def check(first, length, spacing, mark, setback, radius, install, per_metre):
    # Find the greatest whole-metre displacement inside the theatre's band.
    square = radius * radius - setback * setback
    if square < 0:
        return 0
    low, high = 0, radius + 1
    while high - low > 1:
        middle = (low + high) // 2
        if middle * middle <= square:
            low = middle
        else:
            high = middle

    # Round both ends inward to the nearest sampled section.
    begin = max(first, mark - low)
    end = min(length - 1, mark + low)
    left = begin + (first - begin) % spacing
    right = end - (end - first) % spacing
    if right < left:
        return 0
    count = (right - left) // spacing + 1
    # Pair the first and last distances to get twice the average journey out.
    return count * (install + (left + right) * per_metre)

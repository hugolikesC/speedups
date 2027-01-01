"""Estimate bench time in seconds for vertical strips of a wall mosaic.

Each strip starts with one brass tile in reference row zero and ends in
the row containing a descending chalk line. Heights are in millimetres
from the lower edge of row zero. At a boundary the row above owns the mark.
Glass tiles run upward and stone tiles run downward from the brass tile.

Across a removable access panel every tile needs a backing clip. Some
shops use a short jig and must fit an extension once per oversized strip.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.choice((15, 18, 20, 24, 25))
    drop = rng.randint(pitch // 5, pitch // 2)
    first_row = rng.randint(5, 10)
    # The mark is in row zero at this strip and below it at the next.
    crossing = (pitch * first_row + drop - 1) // drop
    height = crossing * drop + rng.randrange(drop)

    brass = rng.randint(20, 40)
    glass = rng.randint(8, 14)
    stone = rng.randint(16, 24)
    placement = ("if", "y", "<", 0, 1, 0,
                 ("*", -stone, "y"), ("*", glass, "y"))

    centre = crossing + rng.randint(-4, 5)
    radius = rng.randint(2, 5)
    clip = rng.randint(3, 7)
    count = ("if", "y", "<", 0, 1, 0, ("-", 1, "y"), ("+", 1, "y"))
    backing = ("if", "x", "<=", 1, -2 * centre, centre**2 - radius**2,
               ("*", clip, count), 0)

    extension = 0
    if rng.randrange(2):
        # Reach excludes the brass tile. The jig works in either direction.
        reach = rng.randint(2, first_row - 1)
        extension = ("if", "y", ">", 1, 0, -reach**2, rng.randint(30, 90), 0)
    bill = ("+", ("+", brass, placement), ("+", backing, extension))
    return n, -drop, height, pitch, bill


def direct(n, a, b, d, expr):
    """Count tiles and set-up seconds one strip at a time."""
    _, (_, brass, placement), (_, backing, extension) = expr
    stone, glass = -placement[6][1], placement[7][1]
    centre = -backing[4] // 2
    radius = isqrt(centre * centre - backing[5])
    clip = backing[6][1]
    if extension:
        capacity = 1 + isqrt(-extension[5])
        setup = extension[6]

    seconds = 0
    height = b
    for column in range(n):
        row = height // d
        tiles = abs(row) + 1
        seconds += brass + (tiles - 1) * (stone if row < 0 else glass)
        if centre - radius <= column <= centre + radius:
            seconds += clip * tiles
        if extension and tiles > capacity:
            seconds += setup
        height += a
    return seconds

"""Signed mass moment of a hanging geometric sculpture in gram-centimetres.

A designer checks the balance about a reference mark on a horizontal beam.
Pendants run from right to left. Snap each ideal position down to a whole
centimetre relative to the mark, even on the negative side. Several pendants
can hang at one notch. The sequence starts with triangles, continues with
squares and sometimes finishes with discs. Outside the central support span
each pendant needs a heavier clip. A positive total means the right side
has the larger moment. Large layouts are synthetic scaling examples.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Advance one or two centimetres per group of d pendants. The mark
    # falls a little before the midpoint so both sides have outer clips.
    step = rng.choice((1, 2))
    d = rng.choice((3, 5, 7, 9))
    mark = n * rng.randint(6, 7) // 16
    b = step * mark + rng.randrange(step)

    split = n * rng.randint(2, 5) // 16
    triangle = rng.randint(12, 18)
    square = rng.randint(21, 29)
    rest = square
    if rng.randrange(2):
        end = n * rng.randint(11, 14) // 16
        disc = rng.randint(31, 38)
        rest = ("if", "x", "<", 0, 1, -end, square, disc)
    plate = ("if", "x", "<", 0, 1, -split, triangle, rest)

    # The two boundary notches still lie on the central support.
    radius = max(1, (b // d) * rng.randint(1, 3) // 4)
    outer = rng.randint(6, 9)
    inner = rng.randint(2, 4)
    clip = ("if", "y", ">", 1, 0, -radius * radius, outer, inner)
    return n, -step, b, d, ("*", "y", ("+", plate, clip))


def direct(n, a, b, d, expr):
    _, plate, clip = expr[2]
    split, triangle, rest = -plate[5], plate[6], plate[7]
    if type(rest) is tuple:
        end, square, disc = -rest[5], rest[6], rest[7]
    else:
        end, square, disc = n, rest, rest
    radius_squared, outer, inner = -clip[5], clip[6], clip[7]

    moment = 0
    for x in range(n):
        y = (a * x + b) // d
        if x < split:
            mass = triangle
        elif x < end:
            mass = square
        else:
            mass = disc
        mass += outer if y * y > radius_squared else inner
        moment += mass * y
    return moment

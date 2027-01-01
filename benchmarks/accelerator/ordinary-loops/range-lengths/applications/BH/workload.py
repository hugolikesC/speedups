"""Measure the asymmetry of a descending scan along a rail.

A probe records positions every two or three millimetres as it moves
toward lower coordinates. The reference mark is at two millimetres.
The score sums cubed signed displacements in cubic millimetres. Samples
equally far on opposite sides of the mark cancel each other.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    base = rng.randint(-2, 10)
    spacing = rng.randint(2, 3)
    return base, n * spacing, -spacing, 2


def total(base, span, step, marker, /):
    return sum((x - marker)**3 for x in range(base, base - span, step))


def check(base, span, step, marker, /):
    # Since step is negative, this rounds the sample count up.
    n = -(span // step)
    # The doubled displacement at index i is mid2 + step * (2*i - n + 1).
    # Here mid2 is the sum of the first and last displacements.
    mid2 = 2 * (base - marker) + (n - 1) * step
    # The centred indices sum to zero, as do their cubes. Their squares
    # sum to n*(n*n - 1)/3. Expand the cube and undo the doubling.
    return n * mid2 * (mid2 * mid2 + (n * n - 1) * step * step) // 8

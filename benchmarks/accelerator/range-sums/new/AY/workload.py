"""Squared length errors for every contiguous sample of printed cloth."""

from random import Random


def _expression(slope, curvature):
    end = ("+", ("var", 0), 1)
    start = ("var", 1)
    length = ("-", end, start)
    rate = ("+", slope, ("*", curvature, ("+", end, start)))
    error = ("*", length, rate)
    return ("*", error, error)


def generate(seed, n):
    draw = Random(seed).getrandbits
    slope = draw(7) - 64
    curvature = 1 + draw(2)
    return ((n,), (1, 1)), _expression(slope, curvature)


def direct(bounds, expr):
    """Record each boundary displacement once and visit every window."""
    rate = expr[1][2]
    slope, curvature = rate[1], rate[2][1]
    displacements = [0]
    total = 0
    for last in range(bounds[0][0]):
        end = last + 1
        displacement = end * (slope + curvature * end)
        for start in range(end):
            error = displacement - displacements[start]
            total += error * error
        displacements.append(displacement)
    return total

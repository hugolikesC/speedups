"""Measure rounding error in a toy game's streak rewards.

Hit x in an unbroken streak earns a base reward that rises by a fixed
number of subpoints per hit. The intended bonus is one point plus up to
a quarter point. The game displays a whole base score and a separate
bonus of either one or two whole points.

Both counters round down. The first shows the base reward in points.
The second adds the fractional part of the bonus and half a point before
rounding. If it advances past the first counter, the game awards two
bonus points. Otherwise it awards one. This rounds the combined reward
to the nearest point, with exact half points going up.

The result sums squared errors in subpoints across n independently
rounded hits. To compare scoring scales in squared points, divide by
the square of the number of subpoints per point.
"""

from math import gcd
from random import Random


def _loss(step, unit, offset):
    # Square the signed error unit*y - step*x + offset.
    return (offset*offset, -2*step*offset, 2*unit*offset,
            step*step, -2*step*unit, unit*unit, 0, 0, 0, 0)


def generate(seed, n):
    rng = Random(seed)
    unit = rng.choice((8, 10, 12, 16, 20, 24, 32, 40, 50, 64, 100))
    # A coprime step visits every subpoint remainder once per cycle.
    # Each cycle takes at most 100 hits and both awards occupy at least
    # a quarter of it. The first 1,000 hits contain at least ten whole
    # cycles with at least two of each award and one switch per cycle.
    step = rng.choice([k for k in range(1, unit//2) if gcd(k, unit) == 1])
    start = rng.randrange(unit, 7*unit)
    fraction = rng.randint(0, unit//4)
    target = start + unit + fraction
    base = (step, start, unit)
    shifted = (step, start + fraction + unit//2, unit)
    two = _loss(step, unit, 2*unit - target)
    one = _loss(step, unit, unit - target)
    return n, base, "<", shifted, two, one


def direct(n, left, rel, right, yes, no):
    """Add each hit's squared shortfall or overpayment in subpoints."""
    step, start, unit = left
    pace, phase, divisor = right
    # The target includes the full point, the shifted counter only half.
    # The coefficient of y gives twice the unit times the error offset.
    target = phase + unit//2
    larger = target + yes[2]//(2*unit)
    smaller = target + no[2]//(2*unit)
    total = 0
    for hit in range(n):
        rise = step*hit
        base = (rise + start)//unit
        shifted = (pace*hit + phase)//divisor
        bonus = larger if base < shifted else smaller
        paid = unit*base + bonus
        intended = target + rise
        error = paid - intended
        total += error*error
    return total

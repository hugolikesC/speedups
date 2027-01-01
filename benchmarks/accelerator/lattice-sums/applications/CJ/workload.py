"""Score a tint adjustment along the seam between two rows of pixels.

Both rows carry the same linear color ramp. A small constant tint shifts
the lower row. This toy color axis uses signed integer ticks with no
clipping or wraparound. Each quantizer rounds down to the start of its
bin, even below zero. The upper pixel has bin index y and the adjusted
neighbor has bin index z.

The preview score charges one or two points per cubed tick discarded
from the lower pixel. Cubing emphasizes the largest errors. Where the
two bin indices differ, a separate fee scores the visible color step.
The fee equals the loss from a few pixels each missing half a bin.
"""

from random import Random


def _loss(step, bias, width, weight, fee):
    # fee + weight * (step*x + bias - width*y)^3
    return (fee + weight*bias**3,
            3*weight*step*bias**2, -3*weight*width*bias**2,
            3*weight*step**2*bias, -6*weight*step*width*bias,
            3*weight*width**2*bias,
            weight*step**3, -3*weight*step**2*width,
            3*weight*step*width**2, -weight*width**3)


def generate(seed, n):
    rng = Random(seed)
    width = 1 << rng.randint(3, 5)
    # An odd gradient visits every residue modulo this power of two.
    # In each block of width pixels exactly abs(tint) pairs disagree.
    # Each block therefore switches rules at least once, and at least
    # 31 complete blocks fit in the first 1000 pixels.
    step = rng.choice((-1, 1)) * rng.randrange(1, width // 4, 2)
    start = rng.randrange(1 - width, width)
    tint = rng.choice((-1, 1)) * rng.randint(1, width // 8)
    weight = rng.randint(1, 2)
    fee = weight * rng.randint(1, 4) * (width // 2)**3
    adjusted = start + tint
    left = (step, start, width)
    right = (step, adjusted, width)
    # A crossing moves the bin origin exactly one width in the direction
    # of the tint. Either bias has magnitude below twice the bin width.
    jump = width if tint > 0 else -width
    yes = _loss(step, adjusted - jump, width, weight, fee)
    no = _loss(step, adjusted, width, weight, 0)
    return n, left, "!=", right, yes, no


def direct(n, left, rel, right, yes, no):
    """Compare vertical neighbors and accumulate discarded ticks cubed."""
    assert rel == "!="
    step, start, width = left
    gradient, adjusted, divisor = right
    jump = width if adjusted > start else -width
    # Recover the quote from the y^3 term and the constant on a crossing.
    weight = -no[9] // (width**3)
    fee = yes[0] - weight*(adjusted - jump)**3
    lost = changes = 0
    for x in range(n):
        upper = (step*x + start) // width
        target = gradient*x + adjusted
        lower = target // divisor
        discarded = target - upper*width
        if upper != lower:
            changes += 1
            discarded -= jump
        lost += discarded*discarded*discarded
    return weight*lost + fee*changes

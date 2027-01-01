"""Check a toy countdown clock against a regular test pulse.

The geared sensor moves a little faster or slower than the reference. It
reports tenths of a second relative to the zero mark, rounded to the nearest
tenth with ties toward the larger reading. The wheel can pass the mark,
but both the display and the reference countdown stop at zero.

Each poll contributes the squared display error in centiseconds. Some clocks
also close a bell contact within a narrow arc on either side of zero. A
missed or unwanted contact costs as much as a preset display error.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    duration = 100 * rng.randint(12, 35)
    pulse = rng.choice((20, 25))
    advance = pulse + rng.choice((-2, -1, 1, 2))
    offset = rng.randint(-5, 5)
    tick = 10

    remaining = ("-", duration, ("*", pulse, "x"))
    reference = ("if", "x", "<", 0, pulse, -duration, remaining, 0)
    display = ("if", "y", ">", 0, 1, 0, ("*", tick, "y"), 0)
    error = ("-", display, reference)
    score = ("*", error, error)

    if rng.randrange(2):
        radius = rng.randint(2, 6)
        penalty = rng.choice((25, 50, 75)) ** 2
        contact = ("if", "y", "<=", 1, 0, -radius**2, penalty, 0)
        # Inside the intended arc charge for silence, outside for ringing.
        mismatch = ("if", "x", "<=", pulse**2, -2*pulse*duration,
                    duration**2 - (radius*tick)**2, ("-", penalty, contact), contact)
        score = ("+", score, mismatch)

    return n, -advance, duration + offset + tick//2, tick, score


def direct(n, a, b, d, expr):
    has_bell = expr[0] == "+"
    if has_bell:
        _, square, mismatch = expr
        contact = mismatch[7]
        radius = isqrt(-contact[5])
        penalty = contact[6]
    else:
        square = expr
    reference = square[1][2]
    pulse, duration = reference[4], -reference[5]

    total = 0
    for x in range(n):
        left = duration - pulse*x
        reading = (b + a*x) // d
        error = max(0, reading)*d - max(0, left)
        total += error*error
        if has_bell:
            should_ring = abs(left) <= radius*d
            ringing = abs(reading) <= radius
            if ringing != should_ring:
                total += penalty
    return total

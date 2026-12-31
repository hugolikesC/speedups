"""Total millilitres for one drip irrigation cycle across numbered garden pots."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # The large pots and the sunny section overlap. Both ends are inclusive.
    large_start, sun_start, large_end, sun_end = sorted(rng.sample(range(1, n - 1), 4))
    standard = 10 * rng.randint(2, 4)
    high = 10 * rng.randint(5, 8)
    shade = rng.randint(3, 6)
    sunny = rng.randint(7, 12)

    # Large pots get higher flow in millilitres per minute.
    flow = ("if", "<=", 1, -large_start - large_end, large_start * large_end,
            high, standard)
    # Shaded pots just outside the sunny section mark the timer boundaries.
    minutes = ("if", "<", 1, -sun_start - sun_end, (sun_start - 1) * (sun_end + 1),
               sunny, shade)
    return n, ("*", flow, minutes)


def _markers(rule):
    # The two integer roots are the original markers for this garden section.
    b, c = rule[3], rule[4]
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2


def direct(n, expr):
    _, flow, minutes = expr
    high, standard = flow[-2:]
    sunny, shade = minutes[-2:]
    large_start, large_end = _markers(flow)
    left_shade, right_shade = _markers(minutes)
    total = 0
    for pot in range(n):
        rate = high if large_start <= pot <= large_end else standard
        duration = sunny if left_shade < pot < right_shade else shade
        total += rate * duration
    return total

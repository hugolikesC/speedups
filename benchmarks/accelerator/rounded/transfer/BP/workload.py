"""Measure time-weighted phase error on a mechanical display drum.

The controller tracks position in thousandths of a panel across turns.
Only whole panels can be shown. It selects the lower panel number even
in reverse, leaving a fractional gap to the target. The calibration score
weights squared gaps by elapsed sample count so late errors cost more.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = 1000
    advance = rng.choice((-1, 1)) * rng.randrange(97, 378, 2)
    offset = rng.randint(-120, 120)
    a, b = advance, offset

    # Expand (x + 1) * (a*x + b - d*y)**2 for the displayed panel y.
    # The mixed coefficient is bounded by 2 * 1000 * (377 + 120).
    c = (b*b, b*b + 2*a*b, -2*b*d,
         a*a + 2*a*b, -2*d*(a+b), d*d,
         a*a, -2*a*d, d*d, 0)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    target = b
    score = 0
    for x in range(n):
        panel = target // d
        gap = target - panel * d
        score += (x + 1) * gap * gap
        target += a
    return score

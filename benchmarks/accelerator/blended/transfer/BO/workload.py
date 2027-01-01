"""Sum squared offsets of off-grid taps in synthetic metronome practice data.

Tap x is paired with grid point x. The tapping clock starts late and gains
a fraction of a millisecond per tap. We round the signed delay down to whole
milliseconds, so negative values mean early taps. Pairing stays fixed even
when extrapolating clock drift over a long test.

Exclude the count-in. A tap outside the inclusive timing window contributes
its full squared delay in ms². Some drills tighten the window after the
opening section. The total measures the contribution of misses to squared
error, with on-time taps contributing zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    d = rng.randint(9, 12)
    a = -rng.randint(3, 4)
    b = rng.randint(29, 36) * d + rng.randrange(d)
    count_in = rng.choice((4, 8))

    def misses(radius):
        return ("if", "y", ">", 1, 0, -radius * radius, ("*", "y", "y"), 0)

    score = misses(rng.randint(16, 22))
    if rng.randrange(2):
        change = rng.choice((24, 32, 40))
        narrow = misses(rng.randint(8, 10))
        score = ("if", "x", "<", 0, 1, -change, score, narrow)

    expr = ("if", "x", "<", 0, 1, -count_in, 0, score)
    return n, a, b, d, expr


def direct(n, a, b, d, expr):
    """Recover the window radii and check each tap against its tolerance."""
    count_in = -expr[5]
    score = expr[7]
    if score[1] == "x":
        change = -score[5]
        opening = isqrt(-score[6][5])
        later = isqrt(-score[7][5])
    else:
        change = n
        opening = later = isqrt(-score[5])

    total = 0
    for tap in range(n):
        if tap < count_in:
            continue
        delay = (a * tap + b) // d
        radius = opening if tap < change else later
        if abs(delay) > radius:
            total += delay * delay
    return total

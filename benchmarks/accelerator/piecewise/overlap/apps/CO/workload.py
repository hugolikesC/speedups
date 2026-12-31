"""Total joules for a gallery light show with variable cue lengths.

The gallery brightens a scene, then lengthens the cues for a slow reveal.
The lights dim before the show returns to its normal pace.
"""

from math import isqrt
from random import Random


def _window(first, stop, active, normal):
    # The two roots are the first and last included cue numbers.
    last = stop - 1
    return ("if", "<=", 1, -first - last, first * last, active, normal)


def generate(seed, n):
    rng = Random(seed)
    brighten, slow, dim, resume = sorted(rng.sample(range(1, n), 4))
    watts = _window(brighten, dim, rng.randint(180, 420), rng.randint(40, 100))
    seconds = _window(slow, resume, rng.randint(9, 20), rng.randint(2, 6))
    return n, ("*", watts, seconds)


def _settings(window):
    # Recover the original inclusive cue numbers from the monic quadratic.
    _, _, _, b, c, active, normal = window
    span = isqrt(b * b - 4 * c)
    return (-b - span) // 2, (-b + span) // 2, active, normal


def direct(n, expr):
    first, last, bright, dim = _settings(expr[1])
    start, end, slow, normal = _settings(expr[2])
    joules = 0
    for cue in range(n):
        watts = bright if first <= cue <= last else dim
        seconds = slow if start <= cue <= end else normal
        joules += watts * seconds
    return joules

"""Count raw recording bytes for a motor bench test lasting n seconds.

Every sample frame stores two bytes per active channel, without headers.
"""

from math import isqrt
from random import Random


def _window(start, end, active, normal):
    # The product (x - start)(x - end) includes both boundary seconds.
    return ("if", "<=", 1, -(start + end), start * end, active, normal)


def generate(seed, n):
    rng = Random(seed)
    # The recorder samples faster during a speed sweep.
    sweep = rng.randint(1, n // 4)
    cruise = rng.randint(n // 2, 2 * n // 3)
    hz = _window(sweep, cruise, rng.choice((4000, 8000, 16000)),
                 rng.choice((250, 500, 1000)))

    # Extra three-axis vibration sensors stay active after the sweep.
    connect = rng.randint(n // 4 + 1, n // 2)
    finish = rng.randint(2 * n // 3 + 1, n - 2)
    channels = rng.randint(2, 4)
    extra = 3 * rng.randint(1, 3)
    frame = _window(connect, finish, 2 * (channels + extra), 2 * channels)
    return n, ("*", hz, frame)


def _settings(rule):
    _, _, _, b, c, active, normal = rule
    span = isqrt(b * b - 4 * c)
    return (-b - span) // 2, (-b + span) // 2, active, normal


def direct(n, expr):
    first, last, fast, slow = _settings(expr[1])
    on, off, expanded, basic = _settings(expr[2])
    total = 0
    for second in range(n):
        samples = fast if first <= second <= last else slow
        frame_bytes = expanded if on <= second <= off else basic
        total += samples * frame_bytes
    return total

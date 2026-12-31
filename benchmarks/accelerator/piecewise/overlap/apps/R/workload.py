"""Stadium gate staffing in person-seconds over an ordered run of admissions.

An arriving club group needs extra stewards. A scanner outage nearby forces
manual ticket checks. Each guest occupies the assigned staff for the full check.
"""

from math import isqrt
from random import Random


def _window(first, last, inside, outside):
    # (x - first) * (x - last) is nonpositive throughout the inclusive window.
    return ("if", "<=", 1, -first - last, first * last, inside, outside)


def generate(seed, n):
    rng = Random(seed)
    group = rng.randint(2, min(180, n // 3))
    first = rng.randint(1, n - group - 1)
    last = first + group - 1
    staff = _window(first, last, rng.randint(2, 3), 1)

    manual = rng.randint(1, min(50, n // 4))
    start = rng.randint(max(1, first - manual), min(last + manual, n - manual - 1))
    seconds = _window(start, start + manual - 1, rng.randint(20, 50), rng.randint(3, 8))
    return n, ("*", staff, seconds)


def _bounds(window):
    # The roots are the first and last affected guest numbers.
    b, c = window[3:5]
    distance = isqrt(b * b - 4 * c)
    return (-b - distance) // 2, (-b + distance) // 2


def direct(n, expr):
    _, staff, seconds = expr
    first, last = _bounds(staff)
    start, end = _bounds(seconds)
    total = 0
    for guest in range(n):
        stewards = staff[5] if first <= guest <= last else staff[6]
        duration = seconds[5] if start <= guest <= end else seconds[6]
        total += stewards * duration
    return total

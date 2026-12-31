"""Estimate staff time for attendee support along an exhibition aisle."""

from math import isqrt
from random import Random


def _coverage(center, offset, radius, inside, outside):
    # The aisle is y = 0 and each booth is one pitch from the next.
    constant = center * center + offset * offset - radius * radius
    return ("if", "<=", 1, -2 * center, constant, inside, outside)


def generate(seed, n):
    rng = Random(seed)
    usual = rng.randint(2, 5)
    busy = usual + rng.randint(2, 6)
    video = rng.randint(35, 55)
    radio = rng.randint(65, 95)
    onsite = rng.randint(110, 165)
    walk = 2 * rng.randint(2, 5)

    requests = ("if", "<", 0, 1, -((n + 4) // 5), busy, usual)
    visit = ("+", onsite, ("*", walk, "x"))
    radius = max(1, n // 4)
    backup = _coverage(2 * n // 3, radius // 2, radius, radio, visit)
    seconds = _coverage(n // 3, 3 * radius // 5, radius, video, backup)
    return n, ("*", requests, seconds)


def _span(rule):
    # Complete the square once to get inclusive integer endpoints.
    center = -rule[3] // 2
    reach = isqrt(center * center - rule[4])
    return center - reach, center + reach


def direct(n, expr):
    """Sum the staff seconds at each booth in this floor plan."""
    _, requests, primary = expr
    _, _, _, _, offset, busy, usual = requests
    end = -offset
    video, backup = primary[5:]
    radio, visit = backup[5:]
    _, onsite, (_, walk, _) = visit
    vl, vr = _span(primary)
    rl, rr = _span(backup)

    total = 0
    for x in range(n):
        count = busy if x < end else usual
        if vl <= x <= vr:
            seconds = video
        elif rl <= x <= rr:
            seconds = radio
        else:
            seconds = onsite + walk * x
        total += count * seconds
    return total

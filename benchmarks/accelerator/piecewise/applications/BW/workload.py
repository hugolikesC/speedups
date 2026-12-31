"""End-of-day byte-days for an append-only event log and its offset index."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    initial = rng.randint(64000, 160000)
    half_step = rng.randint(32, 96)
    mean_bytes = rng.randint(480, 1024)

    # Each daily batch adds two half-steps more events than the previous one.
    count = ("*", ("+", "x", 1), ("+", initial, ("*", half_step, "x")))
    a = mean_bytes * half_step
    b = mean_bytes * (initial + half_step)
    c = mean_bytes * initial
    # Each index entry stores the exclusive end of an event in the log.
    wide = ("if", "<", a, b, c - 2**64, 8, 16)
    width = ("if", "<", a, b, c - 2**32, 4, wide)
    footprint = ("*", count, ("+", mean_bytes, width))

    # Both stores keep a copy throughout the inclusive migration interval.
    start, finish = n // 3, 2 * n // 3
    copies = ("if", "<=", 1, -start - finish, start * finish, 2, 1)
    return n, ("*", copies, footprint)


def direct(n, expr):
    """Maintain the growing event count and charge each daily snapshot."""
    _, copies, (_, count, (_, mean_bytes, width)) = expr
    _, initial, (_, half_step, _) = count[2]
    increment = 2 * half_step
    wide = width[6]
    first_bytes = initial * mean_bytes
    last_small = (first_bytes - width[4] - 1) // mean_bytes
    last_medium = (first_bytes - wide[4] - 1) // mean_bytes
    small = mean_bytes + width[5]
    medium = mean_bytes + wide[5]
    large = mean_bytes + wide[6]

    _, _, _, b, c, both, single = copies
    gap = isqrt(b * b - 4 * c)
    start, finish = (-b - gap) // 2, (-b + gap) // 2

    total = events = 0
    batch = initial
    for day in range(n):
        events += batch
        batch += increment
        if events <= last_small:
            unit = small
        elif events <= last_medium:
            unit = medium
        else:
            unit = large
        total += events * unit * (both if start <= day <= finish else single)
    return total

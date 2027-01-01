"""Count minutes when two packing lines use the same label design.

Each line alternates between two designs, holding one for a fixed number
of minutes. The signed offsets place the start of observation anywhere
in the two schedules, including partway through a run of one design.
"""

from math import lcm


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _runs(width, shift, label, cycle):
    """Half-open intervals for one design inside one joint cycle."""
    repeat = 2 * width
    start = (label * width - shift) % repeat
    # The preceding occurrence can extend past the start of observation.
    if start + width > repeat:
        start -= repeat
    return [(max(0, t), min(cycle, t + width))
            for t in range(start, cycle, repeat)]


def _paired(n, a, b, u, v):
    # At a common multiple of the two full rotations both phases repeat.
    # Within a rotation every matching minute belongs to exactly one
    # intersection of two runs of the same design. Clip once for the tail.
    cycle = lcm(2 * a, 2 * b)
    repeats, tail = divmod(n, cycle)
    answer = 0
    for label in (0, 1):
        left = _runs(a, u, label, cycle)
        right = _runs(b, v, label, cycle)
        for start_a, end_a in left:
            for start_b, end_b in right:
                lo = max(start_a, start_b)
                hi = min(end_a, end_b)
                if lo < hi:
                    answer += repeats * (hi - lo) + max(0, min(hi, tail) - lo)
    return answer


def examples():
    limit = 10**15
    boundary = 234 * 10**12  # Whole rotations for 13- and 9-minute runs.
    schedules = (
        (0, 3, 5, 0, 0),
        (1, 3, 7, -1, 0),
        (1, 7, 9, -7, -9),
        (23, 4, 6, 3, -6),
        (24, 4, 6, 3, -6),
        (25, 4, 6, 3, -6),
        (1999, 13, 8, -limit, limit - 1),
        (limit, 1, 12, 0, -1),
        (limit - 1, 17, 19, limit, -limit),
        (limit - 2, 8, 8, -5, 11),
        (limit - 3, 8, 8, -5, 3),
        (boundary - 1, 13, 9, -2, 9),
        (boundary, 13, 9, -2, 9),
        (boundary + 1, 13, 9, -2, 9),
    )
    return [(n, a, b, 2, u, v, _paired(n, a, b, u, v))
            for n, a, b, u, v in schedules]

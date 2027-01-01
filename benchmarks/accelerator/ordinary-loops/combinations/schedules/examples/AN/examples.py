"""Count seconds when two cyclic counters show the same label.

Both displays in the examples advance one label every second. Their
unwrapped readings differ by u - v at every second. The count is n if
m divides u - v and zero otherwise. This covers an empty interval,
negative offsets and a display with only one label.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def examples():
    limit = 10**15
    day = 86_400
    wide = 666_666_666_666_666
    return [
        (0, 1, 1, 12, -1, 11, 0),
        (1, 1, 1, 24, -7, -7, 1),
        (2, 1, 1, 12, -1, 0, 0),
        (385, 1, 1, 1, -limit, limit, 385),
        (721, 1, 1, 60, -61, -1, 721),
        (722, 1, 1, 60, -61, -2, 0),
        (2000, 1, 1, limit, -1, limit - 1, 2000),

        # Opposite half-day offsets differ by one full day.
        (10**12, 1, 1, day, -43_200, 43_200, 10**12),
        (10**12, 1, 1, day, -43_200, 43_201, 0),

        # The maximum offset difference spans two full cycles.
        (limit, 1, 1, limit, -limit, limit, limit),
        (limit, 1, 1, limit, -limit, limit - 1, 0),
        (limit - 1, 1, 1, limit - 1, -1, limit - 2, limit - 1),
        (limit - 1, 1, 1, limit - 1, -1, limit - 1, 0),

        # Three times wide equals 2 * limit - 2. Check both neighbors.
        (limit, 1, 1, wide, limit - 3, -limit, 0),
        (limit, 1, 1, wide, limit - 2, -limit, limit),
        (limit, 1, 1, wide, limit - 1, -limit, 0),
    ]

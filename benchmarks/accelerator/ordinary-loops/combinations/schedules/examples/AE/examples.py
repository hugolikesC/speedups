"""Count time slots when two packing lines display the same product label.

Both lines currently run a single product. Their controllers still advance
at independent intervals and can start on opposite sides of a tick boundary.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def examples():
    # Every integer, including a negative floor quotient, has remainder
    # zero modulo one. Both displays therefore agree at all n positions.
    limit = 10**15
    windows = [
        # Empty and short windows, with ticks at or beyond either edge.
        (0, limit, 1, -limit, limit),
        (1, limit, limit, limit, -limit),
        (1, limit - 1, limit, -limit, limit - 1),
        (2, limit, limit - 1, -1, limit - 2),
        (3, limit - 1, limit, -limit, -2),
        (7, limit, limit, -7, -6),
        (19, 1, limit, -limit, limit),
        (385, 17, 23, -17, 22),
        (2000, limit, 1, limit - 1, -limit + 1),
        # Long runs include slow displays, one-slot ticks and a zero crossing.
        (10**11 + 1, limit, limit - 7, -limit, limit),
        (10**12, 1, 1, limit, -limit),
        (10**13 + 29, 13, limit, -10**13, -1),
        (limit - 1, limit - 1, 2, -limit, limit - 1),
        (limit, 59, 61, 0, 0),
        (limit, limit, 1, limit, -limit),
    ]
    return [(n, a, b, 1, u, v, n) for n, a, b, u, v in windows]

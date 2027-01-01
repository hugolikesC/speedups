"""Count minutes when two shift boards show the same crew number.

Both boards cycle through crews 0 to m-1. Their signed minute offsets
place the start of crew 0 at different points in the observation window.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _window(n, tick, m, u, v):
    # With equal tick lengths, the unwrapped label difference is q or
    # q + 1. The extra step occurs in the last r minutes of each A tick.
    q, r = divmod(v - u, tick)

    def carries(x):
        # Signed count relative to zero. Even for negative x, divmod
        # leaves a phase in [0, tick), so each step inside the last r
        # minutes increases this count by one.
        blocks, phase = divmod(x, tick)
        return blocks * r + max(0, phase - (tick - r))

    extra = carries(u + n) - carries(u)
    # A difference of any whole number of cycles gives equal displays.
    # Both parts count when there is only one crew.
    matches = n - extra if q % m == 0 else 0
    if (q + 1) % m == 0:
        matches += extra
    return n, tick, tick, m, u, v, matches


def examples():
    limit = 10**15
    long_tick = limit // 3
    return [
        _window(0, 5, 4, -6, -2),
        _window(1, 5, 4, -5, -1),
        _window(1, 5, 4, -4, 0),
        # A four-minute lead leaves one matching minute per five.
        _window(12, 5, 4, -8, -4),
        # A six-minute lead can wrap two crew labels, but never three.
        _window(13, 5, 3, -9, -3),
        _window(13, 5, 2, -9, -3),
        _window(14, 5, 2, -9, -3),
        # B trails A by six minutes in one window and a full tick in the next.
        _window(17, 7, 5, -3, -9),
        _window(23, 7, 3, -11, -18),
        _window(31, 9, 1, -12, -4),
        # Many short ticks, including a full cycle of displacement.
        _window(limit, 45, 24, -47, -91),
        _window(limit - 1, 30, 2, -15, -46),
        _window(limit - 2, 60, 24, -1448, -8),
        # Three long ticks fit, with a final single minute in the first case.
        _window(limit, long_tick, 7, -2 * long_tick, -long_tick - 1),
        _window(limit - 1, long_tick, 2, -2 * long_tick, 1 - long_tick),
        _window(limit, limit - 2, limit, 1 - limit, -2),
    ]

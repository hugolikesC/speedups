"""Count minutes when two scanners select the same rotating paper tray.

A generator target can shadow a fixed interval or modulus with minute
zero. Writing the minute into a caller's list and consuming a calendar
of blocked minutes are observable even if the final count is unchanged.
"""


def together(n, a, b, m):
    return sum((i // a) % m == (i // b) % m for i in range(n))


def apart(n, a, b):
    return sum((i // a) % 4 != (i // b) % 4 for i in range(n))


def shared_setting(n, a, m):
    return sum((i // a) % m == (i // m) % m for i in range(n))


def reuse_stop(n, a, b, m):
    # The range sees the original n before the generator binds n.
    return sum((n // a) % m == (n // b) % m for n in range(n))


def reuse_interval(n, a, b, m):
    return sum((a // a) % m == (a // b) % m for a in range(n))


def reuse_modulus(n, a, b, m):
    return sum((m // a) % m != (m // b) % m for m in range(n))


def shadow_sum(n, a, b, m, sum):
    return sum((i // a) % m == (i // b) % m for i in range(n))


def recorded(n, a, b, m, cursor):
    return sum((cursor[0] // a) % m == (cursor[0] // b) % m
               for cursor[0] in range(n))


def available(n, a, b, m, blocked):
    return sum((i // a) % m == (i // b) % m
               for i in range(n) if not blocked.pop(i, False))


def cases():
    return (
        (together, (721, 5, 8, 6), {}),
        (together, (500, 7, 7), {"m": 2}),
        (together, (612, -3, 8, 6), {}),
        (together, (0, 0, 0, 0), {}),
        (apart, (901, 3, 11), {}),
        (apart, (1, 2, 0), {}),
        (shared_setting, (617, 5, 9), {}),
        (reuse_stop, (721, 5, 8, 6), {}),
        (reuse_stop, (0, 5, 8, 6), {}),
        (reuse_interval, (721, 5, 8, 6), {}),
        (reuse_interval, (0, 5, 8, 6), {}),
        (reuse_modulus, (721, 5, 8, 6), {}),
        (shadow_sum, (721, 5, 8, 6), {"sum": 1}),
        (recorded, (721, 5, 8, 6, [-1]), {}),
        (recorded, (0, 5, 8, 6, [17]), {}),
        (recorded, (3, 5, 0, 6, [17]), {}),
        (recorded, (2, 5, 8, 6, []), {}),
        (available, (721, 5, 8, 6, {0: True, 2: False, 721: True}), {}),
        (available, (10, 5, 8, 6), {"blocked": {2: False}}),
        (available, (5, 0, 8, 6, {0: True, 1: True, 2: False, 3: True}), {}),
    )

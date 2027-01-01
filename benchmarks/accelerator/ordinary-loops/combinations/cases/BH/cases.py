"""Two feeders rotate through loading bays every a and b seconds.

Count seconds in which they occupy the same bay or separate bays. Moving
a remainder inside a division or sampling after a tick can change both
the collision count and whether a divisor is zero.
"""


def shared(n, a, b, m):
    return sum((i // a) % m == (i // b) % m for i in range(n))


def separate(n, a, b, m):
    return sum((i // a) % m != (i // b) % m for i in range(n))


def four_bays(n, a, b):
    return sum((i // a) % 4 == (i // b) % 4 for i in range(n))


def wrap_first(n, a, b, m):
    return sum((i % m) // a == (i // b) % m for i in range(n))


def grouped_divisor(n, a, b, m):
    return sum(i // (a % m) == (i // b) % m for i in range(n))


def continuous(n, a, b, m):
    return sum((i / a) % m == (i // b) % m for i in range(n))


def lower_bay(n, a, b, m):
    return sum((i // a) % m < (i // b) % m for i in range(n))


def extra_bay(n, a, b, m):
    return sum((i // a) % m == (i // b) % (m + 1) for i in range(n))


def second_ahead(n, a, b, m):
    return sum((i // a) % m == ((i + 1) // b) % m for i in range(n))


def after_tick(n, a, b, m):
    return sum((i // a) % m == (i // b) % m for i in range(1, n + 1))


def cases():
    schedule = (509, 3, 7, 5)
    return (
        (shared, schedule, {}),
        (separate, (509, 3), {"b": 7, "m": 5}),
        (four_bays, (769, 6, 9), {}),
        (shared, (1001, 17, 17, 48), {}),
        (separate, (1, 2, 3, 2), {}),
        (shared, (0, 0, 0, 0), {}),
        (shared, (521, -3, 7, 5), {}),
        (separate, (401, 2, True, 3), {}),
        (shared, (521, 3, 7, 0), {}),
        (separate, (521, 0, 7, 5), {}),
        (shared, (4, 2, None, 3), {}),
        (wrap_first, schedule, {}),
        (grouped_divisor, schedule, {}),
        (continuous, schedule, {}),
        (lower_bay, schedule, {}),
        (extra_bay, schedule, {}),
        (second_ahead, schedule, {}),
        (after_tick, schedule, {}),
        (shared, (511, 5, 7, 5), {}),
        (grouped_divisor, (511, 5, 7, 5), {}),
        (grouped_divisor, (0, 5, 7, 5), {}),
    )

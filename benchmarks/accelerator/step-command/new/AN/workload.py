"""Issue ferry passes to vehicle parties using three parallel lanes."""

from itertools import cycle, islice


def generate(seed, ticks):
    # Seed bits select opening car counts and the four booking sizes.
    a = 1 + (seed & 3)
    b = 2 + ((seed >> 2) & 3)
    c = 3 + ((seed >> 4) & 3)
    opening_wait = 4 * (a * (a - 1) + b * (b - 1) + c * (c - 1))
    state = (8 * a, 8 * b, 8 * c, a + b + c, opening_wait)

    # Each pair gives the vehicle count and seconds per vehicle.
    bookings = (
        (2 + ((seed >> 3) & 3), 8),   # cars
        (1 + ((seed >> 1) & 1), 14),  # vans
        (3 + ((seed >> 5) & 3), 6),   # motorcycles
        (1 + (seed & 1), 20),         # trailers
    )
    schedule = tuple(
        (
            (0, 1, 0, 0, 0, 0),
            (0, 0, 1, 0, 0, 0),
            (1, 0, 0, 0, 0, size * seconds),
            (0, 0, 0, 1, 0, size),
            (size, 0, 0, 0, 1, seconds * size * (size - 1) // 2),
        )
        for size, seconds in bookings
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    first, second, third, passes, waiting = state
    parties = tuple((step[3][5], step[2][5], step[4][5]) for step in schedule)
    for size, duration, stagger in islice(cycle(parties), ticks):
        waiting += size * first + stagger
        passes += size
        first, second, third = second, third, first + duration
    return first, second, third, passes, waiting

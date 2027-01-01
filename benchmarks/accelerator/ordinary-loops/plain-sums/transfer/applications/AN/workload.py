"""Count continuous booking periods for a shared resource.

Each pair gives the start and end in integer minutes on one timeline,
with start no later than end. Intervals include both endpoints, so
bookings that touch belong to one period. The result counts periods
regardless of their duration or how many bookings overlap.
"""

from random import Random


def generate(seed, n):
    """Sample requests on a quarter-hour grid in arbitrary order."""
    rng = Random(seed)
    bookings = []
    for _ in range(n):
        start = 15 * rng.randrange(3 * n)
        duration = rng.choice((15, 30, 45, 60, 90, 120))
        bookings.append([start, start + duration])
    return (bookings,)


def total(bookings):
    """A new period starts only after the furthest end reached so far."""
    periods = 0
    latest_end = None
    for start, end in sorted(bookings, key=lambda pair: pair[0]):
        if latest_end is None or start > latest_end:
            periods += 1
            latest_end = end
        elif end > latest_end:
            latest_end = end
    return periods


def check(bookings):
    """Count returns to zero active bookings, processing starts before ends."""
    events = []
    for start, end in bookings:
        events.append((start, False))
        events.append((end, True))

    active = periods = 0
    for minute, is_end in sorted(events):
        if is_end:
            active -= 1
            if active == 0:
                periods += 1
        else:
            active += 1
    return periods

"""Book counts on loan across a school library network."""

from collections import Counter
from itertools import accumulate
from random import Random


def _boundary(term, school_day, minute, horizon):
    """Map a weekday and minute to the nearest reporting grid boundary."""
    day = term * 98 + school_day + 2 * (school_day // 5)
    elapsed = day * 1440 + minute
    period = 40 * 7 * 1440
    return (elapsed * horizon + period // 2) // period


def generate(seed, n, horizon):
    """Generate n grouped loans in account export order."""
    rng = Random(seed)
    # A class visits on a regular weekday, in a half-hour slot, with a
    # fixed number of copies per reading set. Many classes can share a slot.
    visits = tuple(
        (rng.randrange(5), 540 + 30 * rng.randrange(12), rng.randint(12, 28))
        for _ in range(12)
    )
    events = []
    for _ in range(n):
        term = rng.randrange(3)
        if rng.randrange(8) == 0:
            weekday, checkout, copies = rng.choice(visits)
            start = 5 * rng.randrange(11) + weekday
            due = start + rng.choice((5, 10, 10, 15))
            returned = checkout
        else:
            # Individual borrowing peaks after school. Return bins are
            # processed at three scheduled times on school days.
            start = rng.randrange(59)
            checkout = rng.choice((480, 720, 900, 900)) + rng.randrange(60)
            copies = rng.choice((1, 1, 1, 1, 2, 2, 3))
            due = start + rng.choice((1, 2, 4, 5, 5, 9, 10, 10, 10, 15, 20))
            returned = rng.choice((540, 780, 960))

        # The last Friday is a collection day with a final closing scan.
        if due >= 59:
            due, returned = 59, 960
        a = _boundary(term, start, checkout, horizon)
        b = _boundary(term, due, returned, horizon)
        events.append((a, b, copies))
    return horizon, tuple(events)


def direct(horizon, events):
    """Count concurrent copies with a dense difference array on short grids."""
    if not horizon:
        return ()
    changes = [0] * (horizon + 1)
    for start, stop, copies in events:
        changes[start] += copies
        changes[stop] -= copies
    changes.pop()  # The closing boundary is outside the observed timeline.
    return tuple(sorted(Counter(accumulate(changes)).items()))

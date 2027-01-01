"""Count days when sand and clay deliveries compete for one unloading bay.

A brickworks gets a regular shipment of each material. The seed chooses
which contract covers fewer shipments, the first delivery days and the
intervals in days. The last day of each booking window is exclusive.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Leave space for a first delivery on any day of the opening week.
    max_gap = min(7, (10**7 - 6) // max(n, 1))
    if max_gap:
        reduction = rng.randint(1, n // 4) if n >= 4 else 0
        first = rng.randrange(7)
        second = rng.randrange(7)
        gap = rng.randint(1, max_gap)
        interval = rng.randint(1, max_gap)
        longer = (first, first + n * gap, gap)
        shorter = (second, second + (n - reduction) * interval, interval)
    else:
        # When a first-week delay could exceed the day index limit,
        # use n itself as the stop and defer one daily contract by up to 90 days.
        longer = (0, n, 1)
        shorter = (rng.randint(1, 90), n, 1)
    return longer + shorter if rng.randrange(2) else shorter + longer


def total(sand_start, sand_stop, sand_gap, clay_start, clay_stop, clay_gap):
    first = range(sand_start, sand_stop, sand_gap)
    other = range(clay_start, clay_stop, clay_gap)
    if len(first) > len(other):
        first, other = other, first
    return sum(day in other for day in first)


def check(sand_start, sand_stop, sand_gap, clay_start, clay_stop, clay_gap):
    """Merge the two delivery calendars in chronological order."""
    sand = sand_start
    clay = clay_start
    conflicts = 0
    while sand < sand_stop and clay < clay_stop:
        if sand < clay:
            sand += sand_gap
        elif clay < sand:
            clay += clay_gap
        else:
            conflicts += 1
            sand += sand_gap
            clay += clay_gap
    return conflicts

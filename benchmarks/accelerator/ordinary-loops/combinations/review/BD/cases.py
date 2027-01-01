"""A tray feeder and a collector visit sorting bays in the same order.

A second at the same bay counts as a conflict. The outer iterable uses
the enclosing names, but the generator body uses its own index. Reusing
a dwell time or bay count as that index can introduce a zero divisor.
"""


def conflicts(seconds, feed, collect, bays):
    return sum(
        (t // feed) % bays == (t // collect) % bays for t in range(seconds)
    )


def separate(*, collect=17, bays, seconds, feed=3):
    # The call to range precedes binding the generator's local range.
    return sum(
        (range // feed) % bays != (range // collect) % bays
        for range in range(seconds)
    )


def shared(tick, /, *, bays=6, collect, feed=9):
    return sum(
        (tick // feed) % bays == (tick // collect) % bays
        for tick in range(tick)
    )


def shadow_dwell(seconds, feed, collect):
    return sum(
        (feed // feed) % 4 == (feed // collect) % 4
        for feed in range(seconds)
    )


def shadow_count(seconds, bays, *, feed=8, collect=13):
    return sum(
        (bays // feed) % bays != (bays // collect) % bays
        for bays in range(seconds)
    )


def two_shifts(seconds, feed, /, *, bays=7, collect, backup=11):
    # The inner generator captures the current shift's feeder interval.
    return sum(
        sum((t // feed) % bays == (t // collect) % bays for t in range(seconds))
        for feed in (feed, backup)
    )


def always_together(seconds, feed, collect):
    sum = all
    return sum((t // feed) % 5 == (t // collect) % 5 for t in range(seconds))


def local_range(seconds, *, range):
    return sum((t // 4) % 3 == (t // 7) % 3 for t in range(seconds))


def cases():
    return (
        (conflicts, (647, 9, 14, 6), {}),
        (separate, (), {"seconds": 853, "bays": 7}),
        (separate, (), {"feed": 7, "seconds": 643, "collect": 5, "bays": 12}),
        (separate, (), {"seconds": 0}),
        (shared, (647,), {"collect": 14}),
        (shared, (19,), {"feed": 7, "collect": 7, "bays": 8}),
        (shared, (0,), {"collect": None}),
        (shared, (), {"collect": 7, "tick": 641}),
        (shadow_dwell, (0, 9, 4), {}),
        (shadow_dwell, (645, 9, 4), {}),
        (shadow_count, (674, 12), {}),
        (shadow_count, (0,), {"bays": 3}),
        (two_shifts, (527, 8), {"collect": 9}),
        (two_shifts, (17, 4), {"backup": 13, "collect": 4, "bays": 3}),
        (two_shifts, (444, 8), {"backup": 0, "collect": 19}),
        (always_together, (0, 5, 7), {}),
        (always_together, (638, 5, 7), {}),
        (always_together, (638, 5, 5), {}),
        (local_range, (0,), {"range": None}),
        (local_range, (547,), {"range": [4, 7]}),
    )

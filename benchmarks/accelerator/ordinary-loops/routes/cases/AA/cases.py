"""Check intersections of disjoint schedules, mismatched phases and distant dates."""


def shared(start, stop, step, origin, limit, stride):
    first = range(start, stop, step)
    second = range(origin, limit, stride)
    return sum(tick in second for tick in first)


def shorter_first(start, stop, step, origin, limit, stride):
    first = range(start, stop, step)
    second = range(origin, limit, stride)
    if len(first) > len(second):
        first, second = second, first
    return sum(1 for tick in first if tick in second)


def tally(start, stop, step, origin, limit, stride):
    first = range(start, stop, step)
    second = range(origin, limit, stride)
    count = 0
    for tick in first:
        if tick in second:
            count += 1
    return count


def one_tick_later(start, stop, step, origin, limit, stride):
    first = range(start, stop, step)
    second = range(origin, limit, stride)
    return sum(tick + 1 in second for tick in first)


def unmatched(start, stop, step, origin, limit, stride):
    first = range(start, stop, step)
    second = range(origin, limit, stride)
    count = 0
    for tick in first:
        if tick not in second:
            count += 1
    return count


def cases():
    tests = []
    # Adjacent intervals in both directions, followed by an inclusive zero.
    for args in (
        (-1200, 0, 3, 0, 2000, 4),
        (800, 0, -2, 0, -2100, -5),
        (-900, 1, 2, 0, 902, 2),
        # Opposite parity, then a phase difference of two modulo four.
        (-1200, 1400, 6, 1401, -1600, -4),
        (2412, -2400, -12, -2398, 2400, 8),
        (2412, -2400, -12, -2396, 2400, 8),
        (-800, 800, 3, 799, -1200, -5),
    ):
        for fn in (shared, shorter_first, tally):
            tests.append((fn, args, {}))

    # Single ticks matter even when adjacent times round to the same float.
    for base in (2**53 + 1, -(2**63) - 5, 10**60 + 17):
        tests.append((shared, (base - 1, base + 6, 2, base, base + 7, 2), {}))
        tests.append((shorter_first, (base + 5, base - 5, -3, base - 1, base, 4), {}))
        tests.append((tally, (base, base + 4, 1, base + 4, base + 7, 2), {}))

        # Only the final tick matches in these two 385-tick windows.
        tests.append((shared, (base, base + 385, 1, base + 384, base + 769, 1), {}))

    gap = 2**100 + 3
    tests.extend([
        (shorter_first, (-gap, -gap + 500, 1, gap, gap + 400, 1), {}),
        (tally, (-gap, gap + 1, gap, gap, -gap - 1, -gap), {}),
        (shared, (-gap, gap + 1, gap, gap - 1, -gap - 1, -gap), {}),
        (shorter_first, (0, 10, 6, 2, 9, 5), {}),
        (shared, (5, 2, 1, 3, 6, 1), {}),
        (tally, (False, 7, True), dict(origin=6, limit=-1, stride=-2)),
        (shorter_first, (0, 520, 1), dict(origin=1000, limit=1000, stride=-1)),
        # Even an empty first range requires construction of the second.
        (shared, (7, 7, 1, 2, 9, 0), {}),
        (shorter_first, (10, 5, 1, 0, 4, None), {}),
        (tally, (5, 8, False, 0, 4, 1), {}),
        (shared, (0, 500, 1, 0, 300.0, 2), {}),
        # Similar loops that ask different questions.
        (one_tick_later, (0, 1000, 2, 1, 1001, 2), {}),
        (one_tick_later, (700, 0, -1, 701, 800, 2), {}),
        (unmatched, (-500, 500, 2, 1, 1000, 2), {}),
        (unmatched, (900, 0, -2, 900, 0, -2), {}),
    ])
    return tests

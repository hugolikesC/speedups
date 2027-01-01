"""Compare strict and inclusive cutoffs for a schedule starting before zero.

Every turn has a positive, increasing weight. Losing a turn exactly on the
cutoff changes the sum even when it is the first turn. Negative offsets
also distinguish rounding down from truncation towards zero.
"""


def before(n, step, offset, period, cutoff):
    total = 0
    for i in range(n):
        if (step * i + offset) % period < cutoff:
            total += i + 1
    return total


def through(n, step, offset, period, cutoff):
    return sum(i + 1 for i in range(n) if (step * i + offset) % period <= cutoff)


def after(n, step, offset, period, cutoff):
    return sum(i + 1 for i in range(n) if (step * i + offset) % period > cutoff)


def from_mark(n, step, offset, period, cutoff):
    total = 0
    for i in range(n):
        if (step * i + offset) % period >= cutoff:
            total += i + 1
    return total


def open_start(n, step, offset, period, cutoff):
    """The inclusive upper cutoff must not include a turn at phase zero."""
    return sum(i + 1 for i in range(n) if 0 < (step * i + offset) % period <= cutoff)


def cases():
    """Include unreachable cutoffs, repeated ties and a final partial cycle."""
    for n, step, offset, period, cutoff in (
        (1, 1, -1, 7, 6),
        (1, -1, -14, 7, 0),
        (6, 2, -13, 9, 6),  # Only the last turn meets the cutoff.
        (9, 3, -12, 6, 0),
        (17, -3, -7, 10, 3),
        (21, 0, -17, 6, 1),
        (22, 4, -3, 8, 2),
        (35, -2, -9, 5, -1),
        (36, 2, -9, 5, 5),
        (13, 3, -4, 1, 0),
        (15, 2, -10, -7, -3),
        (18, 1, -8, 5, 1.5),
        (491, 3, -10, 7, 4),  # Both endpoints meet the cutoff.
    ):
        for test in (before, through, after, from_mark):
            yield test, (n, step, offset, period, cutoff), {}

    for limit in (0, 1, 6, 7):
        yield open_start, (19, 2, -6, 7), {"cutoff": limit}

    # The zero divisor matters only if the loop actually visits a turn.
    for n in (0, 1):
        yield before, (n, 1, -1, 0, 0), {}
        yield through, (n, 1, -1, 0, 0), {}

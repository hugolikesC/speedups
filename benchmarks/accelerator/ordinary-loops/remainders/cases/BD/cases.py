"""Two counters can agree initially and still wrap at different steps.

A single remainder cannot generally represent their difference. Empty
ranges and filtered ticks can also leave a zero divisor unevaluated.
"""


def elapsed(n, step, offset, period):
    """Control with one ordinary sampling period."""
    return sum((step * i + offset) % period for i in range(n))


def clock_bias(n, left, right):
    """The same elapsed time feeds clocks with different reset periods."""
    total = 0
    for i in range(n):
        total += (i - 2) % left - (i - 2) % right
    return total


def phase_change(n, step, start, delay, period):
    """Subtracting the offsets first would lose the sign across a wrap."""
    return sum((step * i + start) % period - (step * i + start - delay) % period
               for i in range(n))


def squared_gap(n, left, right):
    """Opposite errors can cancel in a sum but still contribute here."""
    total = 0
    for i in range(n):
        total += ((2 * i + 1) % left - (i - 3) % right) ** 2
    return total


def gated_age(n, window, period, limit):
    """Only open ticks require a reading from the second clock."""
    return sum((3 * i - 4) % period for i in range(n) if (i + 2) % window < limit)


def column_shift(n, page, width):
    """Resetting at a page break may change the column on a partial line."""
    return sum(((i + 1) % page) % width - (i + 1) % width for i in range(n))


def cases():
    for n in (0, 1, 9, 64):
        yield elapsed, (n, 3, -2, 7), {}
        yield clock_bias, (n, 5, 8), {}
        yield clock_bias, (n, 5, 0), {}
    for left, right in ((7, 7), (8, 5), (1, 6), (-5, 8), (5, -8)):
        yield clock_bias, (23, left, right), {}
        yield squared_gap, (23, left, right), {}
    for delay in (-1, 0, 1, 6, 7, 8):
        yield phase_change, (16, -3, 1, delay, 7), {}
    for n, limit in ((0, 3), (3, 1), (4, 1), (12, 0), (12, 5)):
        yield gated_age, (n, 5, 0), {"limit": limit}
        yield gated_age, (n, 5, 8), {"limit": limit}
    for page in (7, 8, 9, 16, 17):
        yield column_shift, (53, page, 8), {}
    yield elapsed, (450, -2, 3, 9), {}
    yield clock_bias, (503, 11, 12), {}
    yield phase_change, (577, 4, -1, 3, 9), {}
    yield gated_age, (643, 9, 13), {"limit": 4}

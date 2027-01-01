"""Check signed column offsets and the point at which division by zero fails.

A negative width measures offsets back from the right edge, so the possible
remainders end at zero. Empty jobs and unselected charges never evaluate
their remainder. A zero price still requires evaluation of its operand.
"""


def offsets(n, origin, step, width):
    """Weight each column offset by its one-based print pass."""
    return sum((i + 1) * ((origin + step * i) % width) for i in range(n))


def edge_fee(n, origin, width, limit):
    """A strict cutoff distinguishes an exact edge from its neighbour."""
    total = 0
    for i in range(n):
        if (origin - 3 * i) % width > limit:
            total += (i + 1) ** 2
    return total


def last_column(n, origin):
    """A literal negative divisor places the final column at offset -1."""
    return sum(i + 1 for i in range(n) if (i + origin) % -6 == -1)


def standard_fee(n, width, price):
    """A zero multiplier cannot suppress the remainder in an ordinary sum."""
    return sum(price * ((i + 1) % width) for i in range(n))


def optional_fee(n, first, width, price):
    """Only selected rows evaluate the fee, even when its price is zero."""
    return sum(price * ((i - first) % width) for i in range(n) if i >= first)


def traced_offsets(n, first, width, started):
    """The log includes the row that failed and excludes later rows."""
    total = 0
    for i in range(n):
        started.append(i)
        if i >= first:
            total += (i + 2) % width
    return total


def missing_width(n):
    """A literal zero in the body must remain dormant on an empty job."""
    return sum((i + 1) % 0 for i in range(n))


def cases():
    for width in (6, -6, 1, -1, 0):
        yield offsets, (0, -3, 2, width), {}
        yield offsets, (1, 5, -2, width), {}
        yield offsets, (17, -9, 2), {"width": width}
        yield offsets, (31, 7, -4, width), {}
    yield offsets, (601, -7, 3, -8), {}
    yield offsets, (11, -1, 0, -6), {}

    for limit in (-5, -4, -3, -1, 0, 1):
        yield edge_fee, (19, 6, -4, limit), {}
    yield edge_fee, (16, -1, 5, 2), {}
    yield edge_fee, (600, -5, -8, -2), {}
    yield edge_fee, (0, 1, 0, -1), {}
    yield edge_fee, (8, 1, 0, -1), {}

    for n in (0, 1, 6, 7, 119):
        yield last_column, (n, -1), {}
    yield standard_fee, (513, 6, 2), {}
    yield standard_fee, (0, 0, 0), {}
    yield standard_fee, (512, 0, 0), {}
    yield standard_fee, (12, -6, 0), {}
    yield optional_fee, (10, 10, 0, 3), {}
    yield optional_fee, (10, 9, 0, 3), {}
    yield optional_fee, (10, 9, 0, 0), {}
    yield optional_fee, (20, 3, -5, 2), {}
    yield optional_fee, (20, 3, 5, 2), {}

    for first in (0, 4, 9):
        yield traced_offsets, (9, first, 0, []), {}
    yield traced_offsets, (9, 3, -5), {"started": [-1]}
    yield missing_width, (0,), {}
    yield missing_width, (1,), {}

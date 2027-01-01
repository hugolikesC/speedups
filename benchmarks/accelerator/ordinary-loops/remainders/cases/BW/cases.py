"""Prefixes of walks on a repeating strip, starting before its origin.

Incorrect handling of negative positions or a partial lap can hide in the
total for a full lap. Adjacent stopping points expose the missing step.
"""


def weighted(n, start, step, width):
    """The strip repeats, but the weights continue across the seam."""
    return sum((i + 1) * ((step * i + start) % width) for i in range(n))


def inside(n, start, step, width, limit):
    """A position exactly at the limit must stay outside the marked band."""
    total = 0
    for i in range(n):
        if (step * i + start) % width < limit:
            total += (i + 1) ** 2
    return total


def half_steps(n, start, step, width):
    """Floor the full position in half units before wrapping to a column."""
    return sum(((start + step * i) // 2) % width for i in range(n))


def turn_back(n, start, step, width, pivot, trace):
    """The stride reverses at the pivot. Even a failed read logs its position."""
    total = 0
    for i in range(n):
        trace.append(start)
        total += start % width
        if i == pivot:
            step = -step
        start += step
    return total


def cases():
    """Vary the prefix across wraps, a direction change and the first read."""
    for n in (0, 1, 2, 3, 4, 5, 6, 7, 8, 13, 14, 15, 119):
        yield weighted, (n, -13, 5, 7), {}
        yield inside, (n, -4, -6, 8), {"limit": 2}

    for n in (511, 512, 513):
        yield weighted, (n, -17), {"step": -7, "width": 16}

    for step in (-11, -1, 0, 3, 12):
        yield half_steps, (17, -9, step, 6), {}
        yield inside, (19, -9, step, 6, 3), {}

    for n in (3, 4, 5, 6, 9):
        yield turn_back, (n, -11, 4, 5, 3), {"trace": []}

    # An empty range never evaluates the divisor. A negative divisor changes
    # which side of zero contains the wrapped positions.
    for width in (0, -5):
        for n in (0, 1, 8):
            yield weighted, (n, -7, -3, width), {}
            yield inside, (n, -7, 3, width, 0), {}
            yield turn_back, (n, -7, -3, width, 2, []), {}

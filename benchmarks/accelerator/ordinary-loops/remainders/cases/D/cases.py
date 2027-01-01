"""Sweep thresholds across a repeating position scale in both directions.

Positions cross zero and land on exact period boundaries. A negative
position can have a large positive remainder. Strict and inclusive gates
must disagree precisely at equality, even when the threshold is zero.
"""


def before(n, start, step, period, limit):
    """Weight by sample order so swapping accepted positions can matter."""
    return sum(2 * i + 1 for i in range(n) if (start + step * i) % period < limit)


def through(n, start, step, period, limit):
    total = 0
    for i in range(n):
        if (step * i + start) % period <= limit:
            total += 2 * i + 1
    return total


def moving_gate(n, start, step, period, limit):
    """The gate advances each turn, independently of the position reset."""
    return sum(i + 1 for i in range(n) if (start + step * i) % period < limit + i)


def correction(n, start, step, period):
    """Negate the position before rounding it onto the repeating scale."""
    return sum((i + 1) * (-(start + step * i) % period) for i in range(n))


def cases():
    for limit in (-1, 0, 1, 3, 5, 6, 7, 8):
        for start, step in ((-18, 3), (18, -3)):
            yield before, (17, start, step, 7, limit), {}
            yield through, (17, start, step, 7), {"limit": limit}

    # Crossing a threshold need not admit a sample when positions skip it.
    for limit in (0, 1, 2, 3, 7, 8):
        yield before, (23, -16, 4, 8, limit), {}
        yield moving_gate, (19, 13, -5, 8, limit), {}

    for limit in (-8, -7, -6, -1, 0, 1):
        yield through, (14, -7, 2, -7, limit), {}

    yield before, (1, -1, 3, 7, 6), {}
    yield through, (1, -1, 3, 7, 6), {}
    yield before, (12, -7, 0, 7, 0), {}
    yield through, (12, -7, 0, 7, 0), {}
    yield correction, (31, 21, -4, 7), {}
    yield correction, (37, -21, 4, 7), {}

    # A threshold outside the scale cannot erase a division by zero.
    for n in (0, 1):
        yield before, (n, -1, 2, 0, -1), {}
        yield through, (n, 1, -2, 0, 8), {}

    yield before, (509, -23, 5, 13, 12), {}
    yield through, (509, -23, 5, 13, 12), {}
    yield moving_gate, (503, -16, 3, 17, -4), {}
    yield correction, (521, 23, -5, 13), {}

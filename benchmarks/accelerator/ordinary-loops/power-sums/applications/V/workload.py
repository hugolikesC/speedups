"""Post a signed wear cost for a moving conveyor belt.

An encoder counts ticks across successive belt revolutions. Its zero marks
a planned alignment check, so earlier readings have negative coordinates.
A wear model assigns each sample a cost proportional to the square of its
distance from that mark. The rate is in accounting units per squared tick.
A positive rate records a charge and a negative rate reverses a charge.
The result is the sum in accounting units, zero for an empty run.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    start = -rng.randint(10**8, 10**13)
    stride = rng.randint(2, 64)
    stop = start + n * stride
    rate = rng.choice((-1, 1)) * rng.randint(1, 25)
    return start, stop, stride, rate


def total(start, stop, stride, rate):
    return sum(rate * position**2 for position in range(start, stop, stride))


def check(start, stop, stride, rate):
    """Expand the square at sample index j and sum 1, j and j squared."""
    n = max(0, (stop - start + stride - 1) // stride)
    linear = n * (n - 1) // 2
    square = n * (n - 1) * (2 * n - 1) // 6
    return rate * (n * start**2 + 2 * start * stride * linear + stride**2 * square)

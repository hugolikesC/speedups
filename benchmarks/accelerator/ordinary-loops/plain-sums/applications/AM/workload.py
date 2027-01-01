"""Count placements of two distinct test events in a growing row of slots.

Each candidate recording has a fixed base length plus a number of extra
sample slots. Events A and B need different slots and either can come first.
A row of s slots therefore offers s * (s - 1) placements, twice the number
of unordered pairs. The result counts placements across all candidate rows,
so a pair available at several lengths counts once per length.
"""

from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    start = rng.randint(0, 4)
    stride = rng.randint(1, 3)
    base_slots = rng.randint(1, 5)
    if distant:
        start += 10**10
    stop = start + n * stride
    return start, stop, stride, base_slots


def total(start, stop, stride, base_slots):
    return sum(
        (base_slots + extra) * (base_slots + extra - 1)
        for extra in range(start, stop, stride)
    )


def check(start, stop, stride, base_slots):
    """Count only the placements introduced by each extension."""
    slots = base_slots + start
    placements = slots ** 2 - slots
    result = 0
    for _ in range(len(range(start, stop, stride))):
        result += placements
        # One event in the added block, in either order, or both in it.
        placements += 2 * slots * stride + stride * (stride - 1)
        slots += stride
    return result

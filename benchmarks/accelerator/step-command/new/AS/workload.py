"""Staggered transfers from two fastener presses to a packing bin."""

from random import Random


def _gate(from_fast, fast_lot, slow_lot):
    """Pack the waiting batch, empty one feed bin and receive both new lots."""
    if from_fast:
        return (
            (0, 0, 0, 0, fast_lot),
            (0, 1, 0, 0, slow_lot),
            (1, 0, 0, 0, 0),
            (0, 0, 1, 1, 0),
        )
    return (
        (1, 0, 0, 0, fast_lot),
        (0, 0, 0, 0, slow_lot),
        (0, 1, 0, 0, 0),
        (0, 0, 1, 1, 0),
    )


def generate(seed, ticks):
    """Return counts of individual parts and a repeating three-gate plan."""
    draw = Random(seed).getrandbits
    state = (8 + draw(6), 8 + draw(5), 12 + draw(6), draw(12))
    fast_yield = 16 + draw(3)
    slow_yield = 8 + draw(2)
    strokes = (2 + draw(2), 2 + draw(2), 2 + draw(2))
    schedule = tuple(
        _gate(fast, count * fast_yield, count * slow_yield)
        for fast, count in zip((True, False, True), strokes)
    )
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Apply each gate in order, with both new lots arriving after transfer."""
    fast, slow, waiting, packed = state
    first, second, third = schedule
    a, b = first[0][-1], first[1][-1]
    c, d = second[0][-1], second[1][-1]
    e, f = third[0][-1], third[1][-1]
    cycles, tail = divmod(ticks, 3)
    for _ in range(cycles):
        fast, slow, waiting, packed = a, slow + b, fast, packed + waiting
        fast, slow, waiting, packed = fast + c, d, slow, packed + waiting
        fast, slow, waiting, packed = e, slow + f, fast, packed + waiting
    if tail:
        fast, slow, waiting, packed = a, slow + b, fast, packed + waiting
    if tail == 2:
        fast, slow, waiting, packed = fast + c, d, slow, packed + waiting
    return fast, slow, waiting, packed

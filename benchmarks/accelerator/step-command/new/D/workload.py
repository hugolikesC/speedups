"""A factory fills and seals successive batches of boxed hardware kits."""

from itertools import cycle, islice
from random import Random


def _batch(next_empty, kits_per_carton):
    return (
        (0, 0, 0, 0, 0, next_empty),
        (1, 0, 0, 0, 0, 0),
        (kits_per_carton, 0, 0, 0, 0, 0),
        (0, 1, 0, 1, 0, 0),
        (0, 0, 1, 0, 1, 0),
    )


def generate(seed, ticks):
    """Return starting station loads and a repeating four-product run."""
    draw = Random(seed).getrandbits
    empty = 12 + draw(5)
    filled = 12 + draw(5)
    sealed = 32 + draw(7)
    state = empty, filled, 4 * filled, sealed, 8 * sealed
    schedule = tuple(_batch(12 + draw(5), size) for size in (6, 12, 8, 4))
    return state, schedule, ticks


def direct(state, schedule, ticks):
    """Run one batch per tick, using the opening loads at both stations."""
    if not ticks:
        return state
    empty, filled, kits, sealed, sealed_kits = state
    plan = tuple((step[0][-1], step[2][0]) for step in schedule)
    for next_empty, size in islice(cycle(plan), ticks):
        sealed += filled
        sealed_kits += kits
        filled, kits = empty, empty * size
        empty = next_empty
    return empty, filled, kits, sealed, sealed_kits

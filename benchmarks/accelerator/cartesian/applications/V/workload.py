"""Fictional catering menus evaluated against two staffing allowances."""

from random import Random


def _event(rng):
    # Guests, advance worker-seconds per guest, finishing seconds per guest.
    # Smaller plated dinners have more time per guest than large lunches.
    return rng.choice((
        (24, 105, 30), (36, 95, 28), (48, 90, 24),
        (72, 80, 22), (96, 75, 18), (120, 70, 16),
    ))


def _dish(rng, guests, capacities, actions, prep_base, finish_base):
    capacity = rng.choice(capacities)
    batches = (guests + capacity - 1) // capacity
    steps = rng.choice(actions)
    # More components require handling in advance as well as at the pass.
    seconds_per_portion = prep_base + 2 * steps + rng.randrange(6)
    batch_seconds = rng.randint(60, 120) + capacity * seconds_per_portion
    step_seconds = finish_base + rng.randrange(4)
    return batches, batch_seconds, steps, step_seconds


def _work(column):
    main, side, dessert = (
        ("*", ("col", i, column), ("col", i, column + 1)) for i in range(3)
    )
    return "+", ("+", main, side), dessert


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 to 8192")
    rng = Random(seed)
    guests, prep, finish = _event(rng)
    mains = tuple(
        _dish(rng, guests, (6, 8, 10, 12), (1, 2, 2, 3), 12, 4)
        for _ in range(n)
    )
    sides = tuple(
        _dish(rng, guests, (12, 16, 20, 24), (1, 1, 2), 6, 2)
        for _ in range((3 * n + 3) // 4)
    )
    desserts = tuple(
        _dish(rng, guests, (8, 12, 16), (1, 1, 2, 3), 8, 3)
        for _ in range((n + 1) // 2)
    )
    early = ("-", _work(0), guests * prep)
    late = ("*", guests, ("-", _work(2), finish))
    score = ("+", ("*", early, early), ("*", late, late))
    return (mains, sides, desserts), score

"""Count fuel drums to stage for a depot's pump tests.

Each test starts with a line flush and then draws a fixed number of
millilitres per pump stroke. The crew runs progressively shorter tests.
Each gets its own sealed drums, so leftovers cannot supply the next test.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    drum_ml = rng.choice((30_000, 60_000, 120_000, 200_000))
    flush_ml = rng.randint(500, 3500)
    stroke_ml = rng.randint(35, 190)
    shortest = rng.randint(150, 1200)
    step = -rng.randint(1, 12)
    stop = shortest + step
    first = stop - n * step
    return first, stop, step, stroke_ml, flush_ml, drum_ml


def total(first, stop, step, stroke_ml, flush_ml, drum_ml):
    drums = 0
    for strokes in range(first, stop, step):
        fuel_ml = strokes * stroke_ml + flush_ml
        drums += (fuel_ml + drum_ml - 1) // drum_ml
    return drums


def check(first, stop, step, stroke_ml, flush_ml, drum_ml):
    # Count the tests needing a first drum, then a second, and so on.
    if first <= stop:
        return 0
    tests = 1 + (first - stop - 1) // (-step)
    largest_ml = first * stroke_ml + flush_ml
    reduction_ml = -step * stroke_ml
    drums = 0
    for supplied_ml in range(0, largest_ml, drum_ml):
        # Exactly filling the drums already supplied needs no extra drum.
        last_index = (largest_ml - supplied_ml - 1) // reduction_ml
        drums += min(tests, last_index + 1)
    return drums

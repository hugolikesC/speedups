"""Three nights of storage for sample kits arriving in full cartons."""

from random import Random


NAMES = ("fresh", "middle", "oldest", "today", "tomorrow", "shipped", "kit_nights")
SOURCE = (
    "shipped += oldest\n"
    "oldest, middle, fresh = middle, fresh, 12 * today\n"
    "today, tomorrow = tomorrow, today\n"
    "kit_nights += fresh + middle + oldest"
)


def generate(seed):
    rng = Random(seed)
    fresh, middle, oldest = (rng.randrange(217) for _ in range(3))
    today, tomorrow = rng.randint(4, 18), rng.randint(4, 18)
    shipped = rng.randrange(120001)
    kit_nights = 3 * shipped + fresh + 2 * middle + 3 * oldest
    return fresh, middle, oldest, today, tomorrow, shipped, kit_nights


def direct(state, ticks):
    fresh, middle, oldest, today, tomorrow, shipped, kit_nights = state
    for _ in range(ticks):
        shipped += oldest
        oldest, middle, fresh = middle, fresh, 12 * today
        today, tomorrow = tomorrow, today
        kit_nights += fresh + middle + oldest
    return fresh, middle, oldest, today, tomorrow, shipped, kit_nights

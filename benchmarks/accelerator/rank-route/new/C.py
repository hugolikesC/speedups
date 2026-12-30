import random


TITLE = "Ten easy geocaches for a regional trail guide"
DESCRIPTION = (
    "The guide selects up to ten caches by increasing search difficulty in "
    "half-star units, breaking ties by the extra metres walked off the usual route. "
    "A detour that rejoins farther along replaces part of the original trail."
)


def make(n, seed):
    rng = random.Random(seed)
    hints = ("split boulder", "old gate", "stone bench", "trail fork",
             "carved post", "footbridge", "hollow log", "lookout rail")
    ratings = (2, 3, 3, 4, 4, 4, 5, 5, 6, 6, 7, 8, 9, 10)
    rows = []
    for i in range(n):
        difficulty = rng.choice(ratings)
        # Map distances are recorded in ten-metre steps.
        approach = rng.randint(1, 60)
        if rng.randrange(3):
            departure, replaced = approach, 0
        else:
            departure = rng.randint(1, 60)
            lower = max(1, abs(approach - departure))
            replaced = rng.randint(lower, approach + departure - 1)
        rows.append((difficulty, 10 * approach, 10 * departure, 10 * replaced,
                     f"Trail-{i + 1:04d}", rng.choice(hints)))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return row[1] + row[2] - row[3]


def limit(n):
    return min(n, 10)

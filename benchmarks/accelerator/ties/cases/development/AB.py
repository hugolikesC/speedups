import random

TITLE = "Next pick for flatpack cabinet cartons"
DESCRIPTION = (
    "A flatpack cabinet line picks from the lowest packing layer first, then "
    "the lowest numbered bin, with scan order breaking ties across cartons."
)

# Packing layer, stock bin, component and quantity per carton.
_CONTENTS = (
    (1, 18, "left side panel", 1),
    (1, 12, "right side panel", 1),
    (2, 25, "base panel", 1),
    (2, 21, "top panel", 1),
    (3, 14, "adjustable shelf", 2),
    (3, 31, "back panel", 1),
    (4, 17, "left door", 1),
    (4, 16, "right door", 1),
    (5, 7, "hinge pack", 1),
    (5, 3, "fixing bag", 1),
    (5, 9, "assembly guide", 1),
)


def make(n, seed):
    rng = random.Random(seed)
    cartons = (n + len(_CONTENTS) - 1) // len(_CONTENTS)
    rows = [(carton, *part) for carton in range(1, cartons + 1)
            for part in _CONTENTS]
    # A scan can cover just some of the open cartons' contents.
    rng.shuffle(rows)
    return tuple(rows[:n])


def primary(row):
    return row[1]


def secondary(row):
    return row[2]


def limit(n):
    return 1

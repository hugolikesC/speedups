"""Choose loose drumsticks for a comparison tray."""

import random


TITLE = "Drum shop replacement sticks by weight and delivery"
DESCRIPTION = (
    "Fill a six-stick comparison tray from loose sticks of one model. "
    "Rank by absolute weight difference from a 54-gram reference stick, "
    "then by earliest delivery, keeping scan order on ties."
)


def make(n, seed):
    rng = random.Random(seed)
    # Eight deliveries with slightly different average weights, in tenths of a gram.
    offsets = tuple(rng.randint(-10, 10) for _ in range(8))
    rows = []
    for tag in range(1, n + 1):
        lot = rng.randrange(len(offsets))
        weight = 540 + offsets[lot] + rng.randint(-20, 20) + rng.randint(-15, 15)
        bin_code = f"{rng.choice('ABCDEFGH')}{rng.randint(1, 20):02d}"
        rows.append((weight, lot + 1, tag, bin_code))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return abs(row[0] - 540)


def secondary(row):
    return row[1]


def limit(n):
    return min(n, 6)

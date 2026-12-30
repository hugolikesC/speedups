"""Select landscape drawings for a studio proof sheet."""

import random


TITLE = "Landscape sketch selection for a print proof sheet"
DESCRIPTION = (
    "The studio chooses up to twelve sketches by editorial priority, with grade 1 first. "
    "Within a grade, it prefers the smallest area lost to a 3 by 2 crop, rounded to "
    "the nearest tenth of a percent."
)


def make(n, seed):
    rng = random.Random(seed)
    formats = ((4, 3), (3, 2), (7, 5), (5, 3), (2, 1))
    rows = []
    for accession in range(n):
        grade = rng.choice((1, 2, 2, 3, 3, 3, 4))
        across, down = rng.choice(formats)
        height = rng.randint(1600, 3600)
        width = (height * across + down // 2) // down
        if rng.randrange(3):
            # Removing uneven paper borders changes the scan proportions.
            width -= rng.randrange(100)
            height -= rng.randrange(100)
        rows.append((accession, grade, width, height))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    # The retained area fraction is the smaller scaled side over the larger.
    a, b = 2 * row[2], 3 * row[3]
    span = max(a, b)
    return (1000 * abs(a - b) + span // 2) // span


def limit(n):
    return min(n, 12)

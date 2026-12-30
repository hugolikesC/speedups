from random import Random


TITLE = "Balloon artist pickup queue by window and shaping time"
DESCRIPTION = (
    "A balloon artist selects the next five requests by earliest pickup window, "
    "starting the longest orders in each window first. Shaping time is the number "
    "of pieces times the seconds per piece, with ties kept in booking order."
)


def make(n, seed):
    rng = Random(seed)
    designs = (
        ("sword", 45), ("wand", 60), ("star", 75),
        ("crown", 90), ("rocket", 120), ("guitar", 135),
    )
    palettes = ("blue and white", "violet and gold", "red and silver",
                "teal and yellow", "orange and pink")
    rows = []
    for i in range(n):
        # About five bookings arrive per quarter hour. Customers choose
        # a pickup window within the next four open quarter hours.
        window = i // 5 + rng.choice((1, 1, 1, 2, 2, 3, 4))
        pieces = rng.choice((1, 1, 1, 1, 2, 2, 3))
        design, seconds = rng.choice(designs)
        rows.append((window, pieces, seconds, design, rng.choice(palettes), i + 1))
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[1] * row[2])


def limit(n):
    return min(n, 5)

import random


TITLE = "Kayak club paddle locker restocking trolley"
DESCRIPTION = (
    "A volunteer loads up to eight returned paddles for one trip to the locker. "
    "Paddles go in rack code order, then shortest to longest within each rack, "
    "with matching lengths kept in return order."
)


def make(n, seed):
    rng = random.Random(seed)
    racks = (
        ("A1", (194, 197, 200)),
        ("A2", (197, 200, 203)),
        ("B1", (205, 210, 215)),
        ("B2", (210, 215, 220)),
        ("C1", (220, 225, 230, 235)),
    )
    colours = ("blue", "yellow", "orange", "white")
    returns = []
    for number in range(1, n + 1):
        rack, lengths = rng.choice(racks)
        length_cm = rng.choice(lengths)
        tag = f"PD-{number:04d}"
        returns.append((rack, length_cm, tag, rng.choice(colours)))
    rng.shuffle(returns)
    return tuple(returns)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return min(8, n)

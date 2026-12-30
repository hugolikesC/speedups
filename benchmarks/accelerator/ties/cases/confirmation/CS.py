from random import Random


TITLE = "Choosing a textile roll by usable width"
DESCRIPTION = (
    "For a cut 150 cm wide and 10 m long, the cutting room picks the narrowest "
    "eligible roll, then the shortest remaining length, keeping stock list order on ties."
)


def make(n, seed):
    rng = Random(seed)
    # Usable width excludes the selvages and is rounded down to whole centimetres.
    widths = rng.choices((150, 151, 152, 160, 180, 220), weights=(70, 14, 8, 5, 2, 1), k=n)
    rolls = []
    for roll_id, width_cm in enumerate(widths, 1):
        # A few unopened rolls still have their standard factory lengths.
        if rng.randrange(10) == 0:
            length_cm = rng.choice((1000, 2500, 5000))
        else:
            length_cm = rng.randint(1000, 10000)
        rolls.append((width_cm, length_cm, roll_id))
    rng.shuffle(rolls)
    return tuple(rolls)


def primary(row):
    return row[0]


def secondary(row):
    return row[1]


def limit(n):
    return 1

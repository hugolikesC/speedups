import random


TITLE = "Print studio stencil returns by drawer and sheet area"
DESCRIPTION = (
    "The print studio refiles the entire returns cart in drawer order, stacking "
    "stencils with the largest sheet area first so smaller sheets sit on top. "
    "Equal areas within a drawer retain cart order."
)

_SERIES = ("Stripe", "Border", "Marble", "Ripple", "Grid", "Chevron")
_SHEETS_MM = (
    (100, 150), (150, 150), (150, 200), (200, 200),
    (200, 300), (250, 250), (300, 300), (300, 400),
)


def make(n, seed):
    rng = random.Random(seed)
    rows = []
    for number in range(1, n + 1):
        tag = f"{rng.choice(_SERIES)}-{number:04d}"
        drawer = f"{rng.choice('ABCD')}{rng.randint(1, 12):02d}"
        width, height = rng.choice(_SHEETS_MM)
        rows.append((tag, drawer, width, height))
    return tuple(rows)


def primary(row):
    return row[1]


def secondary(row):
    return -(row[2] * row[3])


def limit(n):
    return None

import random


TITLE = "Gallery framing requests for the next glazing shift"
DESCRIPTION = (
    "The gallery selects up to twelve framing requests by earliest installation day. "
    "For each day, the framer cuts larger panes first so smaller ones can use "
    "offcuts, keeping equal areas in intake order."
)


def make(n, seed):
    rng = random.Random(seed)
    standard_mm = (
        (200, 250), (240, 300), (300, 400), (400, 500),
        (500, 700), (600, 800), (700, 1000),
    )
    requests = []
    for ticket in range(1, n + 1):
        days_until_install = rng.randint(1, 21)
        if rng.randrange(5) == 0:
            # Custom frames are measured to the nearest five millimetres.
            width = rng.randrange(180, 701, 5)
            height = rng.randrange(230, 951, 5)
        else:
            width, height = rng.choice(standard_mm)
        requests.append((days_until_install, width, height, f"FR-{ticket:04d}"))
    return tuple(requests)


def primary(row):
    return row[0]


def secondary(row):
    return -(row[1] * row[2])


def limit(n):
    return min(n, 12)

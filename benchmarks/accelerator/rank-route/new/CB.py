import random


TITLE = "Kite festival demonstration shortlist"
DESCRIPTION = (
    "The festival selects up to twelve kite demonstrations by highest combined "
    "score for control, design and choreography. Shorter rigging time breaks "
    "ties, followed by submission order."
)


def make(n, seed):
    rng = random.Random(seed)
    # Each format has a typical minimum rigging time in minutes.
    formats = (
        ("Solo ballet", 2),
        ("Ribbon tails", 3),
        ("Stunt pair", 4),
        ("Box kite train", 5),
        ("Giant manta", 6),
    )
    entries = []
    for number in range(1, n + 1):
        style, minimum = rng.choice(formats)
        rigging = minimum + rng.randrange(4)
        control = rng.randint(1, 10)
        design = rng.randint(1, 10)
        choreography = rng.randint(1, 10)
        entries.append((f"K-{number:04d}", style, rigging, control, design, choreography))
    return tuple(entries)


def primary(row):
    return -(row[3] + row[4] + row[5])


def secondary(row):
    return row[2]


def limit(n):
    return min(n, 12)

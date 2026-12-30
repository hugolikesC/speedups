from random import Random


TITLE = "Packing course signs for a local walking race"
DESCRIPTION = (
    "Crews load the five section crates for a 10 km walking race in letter order, "
    "packing signs for the farthest posts first so the nearest are on top. "
    "Signs for the same post retain print order."
)


def make(n, seed):
    rng = Random(seed)
    signs = []
    while len(signs) < n:
        section = rng.choice("ABCDE")
        # Distance from the start of this two-kilometre section, to the nearest 5 m.
        metres = 5 * rng.randrange(400)
        face = rng.choice(("Course arrow", "Turn ahead", "Keep left", "Route marker"))
        signs.append((section, metres, face, len(signs) + 1))
        if len(signs) < n and rng.randrange(4) == 0:
            signs.append((section, metres, "Race in progress", len(signs) + 1))
    return tuple(signs)


def primary(row):
    return row[0]


def secondary(row):
    return -row[1]


def limit(n):
    return None

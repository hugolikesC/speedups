import random


TITLE = "Hardware store tool rack restock tickets"
DESCRIPTION = (
    "A hardware store collects restock tickets from the highest rack down and "
    "prints them by ascending rack number and then by supplier code, ignoring "
    "case, spaces and hyphens."
)

_FAMILIES = (
    ("HSS", "SDS", "MASON"),
    ("PH", "PZ", "TORX"),
    ("HEX", "SOCK"),
    ("FILE", "RASP"),
    ("SAW", "BLADE"),
    ("HAM", "MALLET"),
)


def make(n, seed):
    """Each ticket records its rack, raw supplier code, ticket number and quantity."""
    rng = random.Random(seed)
    racks = [[] for _ in _FAMILIES]
    last = [None] * len(racks)
    # Drill and driver bits account for most of the replenishment work.
    visits = rng.choices(range(len(racks)), cum_weights=(58, 80, 90, 95, 98, 100), k=n)
    for ticket, rack in enumerate(visits, 1):
        # Separate bins occasionally request the same part.
        if not racks[rack] or rng.randrange(12):
            last[rack] = rng.choice(_FAMILIES[rack]), rng.randrange(10000, 100000)
        family, part = last[rack]
        if rng.randrange(2):
            family = family.lower()
        code = family + rng.choice(("-", " ", "")) + str(part)
        racks[rack].append((rack + 1, code, ticket, rng.randint(1, 8)))
    return tuple(row for rack in reversed(racks) for row in rack)


def primary(row):
    return row[0]


def secondary(row):
    return row[1].replace(" ", "").replace("-", "").upper()


def limit(n):
    return None

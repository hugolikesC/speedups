from random import Random

TITLE = "Birdwatching reports by walk and bird name"
DESCRIPTION = (
    "Shuffled sightings record the walk, bird name, stop and count, and sort by "
    "walk number then by the case-folded bird name with whitespace collapsed."
)

# Raw spellings from synthetic field sheets, including inconsistent spacing.
_NAMES = (
    "Ambercrest Finch", "ambercrest finch", " AMBERCREST  FINCH",
    "Bluebank Rail", "bluebank   rail ", "Copperbill Duck", "COPPERBILL DUCK",
    "Dunebank Wren", "dunebank wren", "Driftwood Heron", "Driftwood  Heron",
    "Fogwing Swift", "Greywake Grebe", "Lakecrest Gull", "lakecrest gull",
    "Marshlight Kite", "Pebble Bay Tern", "PEBBLE   BAY TERN ",
    "Pinecrest Thrush", "Reedtip Sparrow", " reedtip  sparrow",
    "Rusttail Plover", "Silverbrow Warbler", "Slatecap Lark",
)


def make(n, seed):
    rng = Random(seed)
    rows = []
    walk = 1
    while len(rows) < n:
        left = n - len(rows)
        # Leave at least 16 reports for the next walk if one is needed.
        size = left if left <= 64 else rng.randint(16, min(64, left - 16))
        for _ in range(size):
            rows.append((walk, rng.choice(_NAMES), rng.randint(1, 8), rng.randint(1, 12)))
        walk += 1
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return None

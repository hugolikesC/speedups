import random


TITLE = "First marine cargo lot by berth and commodity"
DESCRIPTION = (
    "A port selects the first lot on a nearly sorted manifest by ascending berth "
    "number and then by commodity name after case folding and whitespace normalization."
)

_CARGO = (
    "Bagged rice", " BAGGED   RICE",
    "Coffee beans", "coffee  BEANS ",
    "Copper wire", " COPPER  wire",
    "Paper reels", "paper   reels ",
    "Steel coils", " STEEL  COILS ",
    "Timber packs", "timber  PACKS",
    "Wood pulp", " WOOD   pulp",
)


def make(n, seed):
    rng = random.Random(seed)
    # Berth number, manifest wording, lot number and tonnes.
    rows = [
        (1 + i // 4, rng.choice(_CARGO), i + 1, rng.randint(10, 900))
        for i in range(n)
    ]
    # Occasional adjacent entries arrive out of order across a berth boundary.
    for start in range(4, n, 64):
        j = rng.randrange(start, min(start + 64, n), 4)
        rows[j - 1], rows[j] = rows[j], rows[j - 1]
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return 1

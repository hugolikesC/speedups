from random import Random


TITLE = "Print shop paper sizes for a single stock run"
DESCRIPTION = (
    "Shuffled print tickets for one stock run share a paper weight and sort "
    "by weight, then alphabetically by size name after normalizing case, "
    "hyphens and whitespace."
)

_SIZE_LABELS = (
    "A3", " a3", "A4", "a4 ", "A5", " a5 ", "A6", "a6",
    "B4", "b4", "B5", " b5 ", "SRA3", "sra3 ",
    "US Letter", "US-LETTER", " us  letter ",
    "US Legal", "US-LEGAL", "us  legal ",
    "Half Letter", "half-letter", " HALF  LETTER",
)


def make(n, seed):
    rng = Random(seed)
    grams_per_square_metre = rng.choice((80, 90, 100, 120, 160))
    # Weight, raw size label, sheet count and ticket number.
    rows = [(grams_per_square_metre, rng.choice(_SIZE_LABELS), rng.randint(1, 250), ticket)
            for ticket in range(1, n + 1)]
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().replace("-", " ").split())


def limit(n):
    return min(n, 64)

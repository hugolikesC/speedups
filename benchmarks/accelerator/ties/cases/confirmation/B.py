"""A bookseller's catalogue of print editions."""

import random


TITLE = "Book editions by catalogue code"
DESCRIPTION = (
    "A nearly sorted catalogue lists print editions by title code and then by "
    "case-folded edition label with whitespace collapsed, retaining binding and print year."
)

_LABELS = (
    "First edition", " FIRST  EDITION ", "Second edition", "Revised edition",
    "Revised\tEdition", "Large print", "large  PRINT", "Illustrated edition",
    "Großdruck", "GROSSDRUCK",
)
_BINDINGS = ("cloth", "paperback", "hardback", "spiral")


def make(n, seed):
    rng = random.Random(seed)
    code = rng.randrange(100000, 700000)
    extras = n // 24
    swaps = n // 40
    rows = []
    for i in range(n):
        # Choose positions for extra editions and adjacent swaps without replacement.
        if i and extras and rng.randrange(n - i) < extras:
            extras -= 1
        else:
            code += rng.randint(1, 4)
        rows.append((code, rng.choice(_LABELS), rng.choice(_BINDINGS), rng.randint(1985, 2025)))
        if i and swaps and rng.randrange(n - i) < swaps:
            rows[i - 1], rows[i] = rows[i], rows[i - 1]
            swaps -= 1
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    return " ".join(row[1].casefold().split())


def limit(n):
    return min(20, n)

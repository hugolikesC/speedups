"""Arrange books from a return cart for reshelving."""

from random import Random
from string import ascii_uppercase


TITLE = "Library returns by shelf mark and spine label"
DESCRIPTION = "Shuffled books have mostly distinct shelf marks and sort by mark, then by numeric volume and part on the spine, with identical copies kept in cart order."


def make(n, seed):
    rng = Random(seed)
    repeats = n // 16
    marks = rng.sample(range(260000), n - repeats)
    rows = []
    for i, code in enumerate(marks):
        section, title = divmod(code, 10000)
        mark = f"{ascii_uppercase[section]}-{title:04d}"
        volume = rng.randint(1, 24)
        spine = f"{volume}.{rng.randint(1, 12)}"
        rows.append((mark, spine, len(rows) + 1))
        if i < repeats:
            # Another volume or a second copy with its own accession number.
            if rng.randrange(2):
                spine = f"{volume + 1}.{rng.randint(1, 12)}"
            rows.append((mark, spine, len(rows) + 1))
    rng.shuffle(rows)
    return tuple(rows)


def primary(row):
    return row[0]


def secondary(row):
    volume, part = row[1].split(".")
    # The part number ranges from 1 to 12.
    return int(volume) * 100 + int(part)


def limit(n):
    return max(1, n // 10)

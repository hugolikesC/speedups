"""Count square tiles for a series of framed mosaic panels.

A workshop has a sample and needs one panel of each of the next n sizes.
The sample dimensions count only the centre tiles. Each new centre gains
fixed numbers of columns and rows. A border one tile wide surrounds it.
The order includes the borders and excludes the sample.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    sample_width = rng.randint(12, 36)
    sample_height = rng.randint(6, 18)
    added_columns = rng.randint(3, 6)
    added_rows = rng.randint(1, 2)
    return n, sample_width, sample_height, added_columns, added_rows


def total(n, sample_width, sample_height, added_columns, added_rows):
    tiles = 0
    width = sample_width
    height = sample_height
    for _ in range(n):
        width += added_columns
        height += added_rows
        tiles += width * height + 2 * (width + height) + 4
    return tiles


def check(n, sample_width, sample_height, added_columns, added_rows):
    # Reconstruct each complete rectangle directly from its size number.
    return sum(
        (sample_width + 2 + (i + 1) * added_columns)
        * (sample_height + 2 + (i + 1) * added_rows)
        for i in range(n)
    )

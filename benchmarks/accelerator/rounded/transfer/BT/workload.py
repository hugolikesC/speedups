"""Mosaic backing mesh lost across a series of widening rectangular panels.

The pattern needs one row per complete tile column plus fixed border rows.
The shop pays for mesh by area and discards the narrow strip beyond the
last whole column. Total waste is in hundredths of a square millimetre.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Widths are in hundredths of a millimetre, including the grout pitch.
    a = rng.randint(3, 11)
    b = rng.randint(12500, 22000)
    d = rng.randint(1050, 2380)
    row_mm = rng.randint(8, 14)
    border_mm = row_mm * rng.randint(1, 3)

    # With y full columns the discarded rectangle has dimensions
    # (b + a*x - d*y) by (border_mm + row_mm*y).
    c = (
        b * border_mm,
        a * border_mm,
        b * row_mm - d * border_mm,
        0,
        a * row_mm,
        -d * row_mm,
        0, 0, 0, 0,
    )
    return n, a, b, d, c


def direct(n, a, b, d, c):
    border_mm = c[0] // b
    row_mm = -c[5] // d
    waste = 0
    for x in range(n):
        columns, trim = divmod(b + a * x, d)
        height_mm = border_mm + columns * row_mm
        waste += height_mm * trim
    return waste

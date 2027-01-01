"""Total installation quotes in cents across a series of square floors.

Each floor is slightly wider than the last. Full tiles fill a square grid.
The installer leaves any leftover width for a separate border contractor.
Each successive row costs more per tile to carry supplies from the door.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # All lengths use hundredths of a millimetre. The pitch includes grout.
    a = rng.randint(3, 11)
    b = 100 * rng.randint(1800, 4200)
    pitch_units = rng.choice((3, 4, 5, 6, 8, 9, 10, 12))
    d = pitch_units * 5000

    setup = 100 * rng.randint(25, 90)
    alignment = rng.randint(35, 120)
    first_tile = pitch_units * pitch_units * rng.randint(8, 16)
    row_increment = 2 * rng.randint(1, 3)

    # With y full rows and y tiles per row, the extra carrying cost
    # is row_increment times y * (0 + 1 + ... + y-1).
    half = row_increment // 2
    c = (setup, 0, alignment, 0, 0, first_tile - half, 0, 0, 0, half)
    return n, a, b, d, c


def direct(n, a, b, d, c):
    setup, alignment = c[0], c[2]
    first_tile = c[5] + c[9]
    row_increment = 2 * c[9]
    total = 0
    for x in range(n):
        rows = (a * x + b) // d
        last_tile = first_tile + (rows - 1) * row_increment
        # Every row contains the same number of tiles, so the average
        # unit price is the midpoint of the first and last row prices.
        tiles = rows * rows
        total += setup + alignment * rows + tiles * (first_tile + last_tile) // 2
    return total

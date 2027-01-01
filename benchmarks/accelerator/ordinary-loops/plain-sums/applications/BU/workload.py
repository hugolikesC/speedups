"""Total the calibration correction for a patch on a film scanner.

The row encoder measures travel along the film and the column encoder
measures position across it. Both use the same pitch. A reference mark
sets the row and column offsets. The synthetic calibration rule assigns
one correction count per squared tick of distance from the mark. The
result is the sum of correction counts over all samples in the patch.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    first_row = rng.randint(0, 4)
    first_column = rng.randint(0, 4)
    row_offset = rng.randint(1, 5)
    column_offset = rng.randint(1, 5)
    if distant:
        first_row += 10**10
    return (
        first_row, first_row + rows, first_column, first_column + columns,
        row_offset, column_offset,
    )


def total(first_row, stop_row, first_column, stop_column, row_offset, column_offset):
    return sum(
        (row - row_offset)**2 + (column - column_offset)**2
        for row in range(first_row, stop_row)
        for column in range(first_column, stop_column)
    )


def check(first_row, stop_row, first_column, stop_column, row_offset, column_offset):
    # For k consecutive ticks, the mean square is the squared midpoint
    # plus the variance (k**2 - 1) / 12. Double each signed midpoint
    # and combine both axes before dividing to keep all arithmetic exact.
    rows = stop_row - first_row
    columns = stop_column - first_column
    r = first_row + stop_row - 1 - 2 * row_offset
    c = first_column + stop_column - 1 - 2 * column_offset
    scaled = 3 * (r*r + c*c) + rows*rows + columns*columns - 2
    return rows * columns * scaled // 12

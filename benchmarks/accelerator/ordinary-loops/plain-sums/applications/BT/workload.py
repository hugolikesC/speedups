"""Price a rectangular sample of cells in an unindexed text archive.

Each lookup starts at the first row and then scans fields from the start
of the selected row. Rows and columns are numbered from one. The service
charges a fixed number of microcredits per row visited and another per
field inspected. The result is the total microcredits for all lookups.
"""

from math import isqrt
from random import Random


def generate(seed, n, distant):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    first_row = rng.randint(1, 4) + (10**10 if distant else 0)
    first_col = rng.randint(1, 4)
    row_step = rng.randint(1, 3)
    col_step = rng.randint(1, 3)
    row_stop = first_row + rows * row_step
    col_stop = first_col + columns * col_step
    row_fee = rng.randint(1, 5)
    field_fee = rng.randint(1, 5)
    return (first_row, row_stop, row_step, first_col, col_stop, col_step,
            row_fee, field_fee)


def total(first_row, row_stop, row_step, first_col, col_stop, col_step,
          row_fee, field_fee):
    cost = 0
    for row in range(first_row, row_stop, row_step):
        for col in range(first_col, col_stop, col_step):
            cost += row_fee * row + field_fee * col
    return cost


def check(first_row, row_stop, row_step, first_col, col_stop, col_step,
          row_fee, field_fee):
    # Opposite sample positions have a constant combined price. Pairing
    # each cell with its opposite counts the whole bill exactly twice.
    rows = len(range(first_row, row_stop, row_step))
    columns = len(range(first_col, col_stop, col_step))
    row_pair = first_row + row_stop - row_step
    col_pair = first_col + col_stop - col_step
    pair_cost = row_fee * row_pair + field_fee * col_pair
    return rows * columns * pair_cost // 2

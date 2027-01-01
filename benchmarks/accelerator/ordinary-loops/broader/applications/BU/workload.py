"""Count stock a warehouse cart can retrieve on a single charge per trip.

Each tile has a bin. The stock list gives unit counts one row at a time.
The cart moves along rows and columns, with both spacings measured in metres.
It can empty one bin and recharge at its home tile after each round trip.
The answer counts all units reachable over as many trips as needed.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    columns = max(1, isqrt(n))
    rows = (n + columns - 1) // columns
    home_col = rng.randrange(columns)
    home_row = rng.randrange(rows) if rows else 0
    col_spacing = rng.randint(2, 4)
    row_spacing = rng.randint(3, 7)

    # Size the charge so that typically only part of the floor is in reach.
    across = max(home_col, columns - 1 - home_col) * col_spacing
    along = max(home_row, rows - 1 - home_row) * row_spacing
    budget = max(1, (across + along) * rng.randint(75, 125) // 100)
    stock = [rng.randint(0, 24) for _ in range(rows * columns)]
    return stock, columns, home_col, home_row, col_spacing, row_spacing, budget


def total(stock, columns, home_col, home_row, col_spacing, row_spacing, budget):
    one_way = budget // 2
    units = 0
    for row in range(len(stock) // columns):
        remaining = one_way - abs(row - home_row) * row_spacing
        if remaining < 0:
            continue
        # Reachable bins in this row form one interval, clipped at both walls.
        span = remaining // col_spacing
        start = max(0, home_col - span)
        stop = min(columns, home_col + span + 1)
        base = row * columns
        units += sum(stock[base + start:base + stop])
    return units


def check(stock, columns, home_col, home_row, col_spacing, row_spacing, budget):
    units = 0
    for index, quantity in enumerate(stock):
        row, col = divmod(index, columns)
        horizontal = abs(col - home_col) * col_spacing
        vertical = abs(row - home_row) * row_spacing
        if 2 * (horizontal + vertical) <= budget:
            units += quantity
    return units

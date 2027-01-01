"""Price one sample sticker sheet for every available layout.

The printer offers row counts in steps of two and column counts in steps
of three. Each sheet costs one cent per sticker plus a fixed setup fee in
cents. The result is the full order cost in cents, zero for no layouts.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    row_base = rng.randint(1, 8)
    col_base = rng.randint(1, 8)
    row_step = 2
    col_step = 3
    fee = rng.randint(5, 25)
    return (row_base, rows * row_step, row_step,
            col_base, columns * col_step, col_step, fee)


def total(row_base, row_span, row_step, col_base, col_span, col_step, fee, /):
    cents = 0
    for row in range(row_base, row_span + row_base, row_step):
        for col in range(col_base, col_base + col_span, col_step):
            cents += row * col + fee
    return cents


def check(row_base, row_span, row_step, col_base, col_span, col_step, fee, /):
    # Pair the first and last values along each axis. Every row count
    # occurs with every column count, so the two sums multiply.
    rows = row_span // row_step
    columns = col_span // col_step
    row_sum = rows * (2 * row_base + row_span - row_step) // 2
    col_sum = columns * (2 * col_base + col_span - col_step) // 2
    return row_sum * col_sum + rows * columns * fee

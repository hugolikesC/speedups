"""Sum squared tool displacements over a rectangle of machine settings.

Each index unit moves the tool one millimetre along one of two axes
set 60 degrees apart. The squared distance from zero in square millimetres
is row squared plus column squared plus their product. The sweep increases
the row setting and decreases the column setting, allowing either to cross
zero. An empty sweep contributes zero.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    row_start = rng.randint(-9, 2)
    col_start = rng.randint(-2, 9)
    row_step = rng.randint(1, 3)
    col_step = -rng.randint(1, 3)
    row_span = rows * row_step
    col_span = columns * abs(col_step)
    return row_start, row_span, row_step, col_start, col_span, col_step


def total(row_start, row_span, row_step, col_start, col_span, col_step, /):
    result = 0
    for row in range(row_start, row_start + row_span, row_step):
        for col in range(col_start, col_start - col_span, col_step):
            result += row**2 + row * col + col**2
    return result


def check(row_start, row_span, row_step, col_start, col_span, col_step, /):
    rows = row_span // row_step
    cols = col_span // abs(col_step)
    # Use twice the mean of each progression. Since all pairs occur,
    # the mean product equals the product of the two means.
    r = 2 * row_start + (rows - 1) * row_step
    c = 2 * col_start + (cols - 1) * col_step
    # Each mean square adds the variance (count**2 - 1) * step**2 / 12
    # to the squared mean. Multiplication by the cell count covers empty axes.
    spread = (rows**2 - 1) * row_step**2 + (cols**2 - 1) * col_step**2
    return rows * cols * (3 * (r**2 + r * c + c**2) + spread) // 12

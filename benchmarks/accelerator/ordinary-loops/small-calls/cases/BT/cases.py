"""Check grid sizes when parameter names also serve as loop variables.

Python captures the outer range once and rebuilds the inner range for each
row. A shared bound can therefore describe a rectangle, a triangle or a
growing set of columns. A large argument can also be overwritten entirely.
"""


def grid(rows, columns):
    total = 0
    for row in range(rows):
        for column in range(columns):
            total += (row + 1) * (column + 1)
    return total


def shared_end(left, top, stop):
    total = 0
    for x in range(left, stop):
        for y in range(top, stop):
            total += (x - y) ** 2
    return total


def row_parameter(row, columns):
    total = 0
    for row in range(row):
        for column in range(columns):
            total += 3 * row + column
    return total


def lower_triangle(side):
    total = 0
    for side in range(side):
        for column in range(side):
            total += side - column
    return total


def reset_total(columns, total=0):
    total = 7
    for row in range(total):
        for column in range(columns):
            total += column + 1
    return total


def double_columns(rows, total):
    for row in range(rows):
        for column in range(total):
            total += 1
    return total


def cases():
    end = 10**12
    return [
        (grid, (383, 1), {}),
        (grid, (16, 24), {}),
        (grid, (11,), {"columns": 35}),
        (grid, (385, 0), {}),
        (grid, (0, None), {}),
        (grid, (1, None), {}),
        (shared_end, (end - 2, end - 3, end), {}),
        (shared_end, (end - 24, end - 16, end), {}),
        (shared_end, (-11, -35, 0), {}),
        (row_parameter, (16, 24), {}),
        (row_parameter, (), {"columns": 11, "row": 35}),
        (row_parameter, (-end, 8), {}),
        (lower_triangle, (28,), {}),
        (lower_triangle, (29,), {}),
        (reset_total, (2, end), {}),
        (reset_total, (55,), {}),
        (reset_total, (55,), {"total": None}),
        (double_columns, (7, 3), {}),
        (double_columns, (2, 128), {}),
        (double_columns, (8, 2), {}),
    ]

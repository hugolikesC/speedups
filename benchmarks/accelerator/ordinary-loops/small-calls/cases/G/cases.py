"""Grid work depends on both range lengths, including defaulted bounds.

Small sides can cover more than 384 cells. An empty inner range still
gets constructed for every row, but an empty outer range skips it entirely.
"""


def grid_weight(rows, columns):
    weight = 0
    for row in range(rows):
        for column in range(columns):
            weight += (row + 1) * (column + 1)
    return weight


def generated_weight(rows, columns):
    return sum(
        (row + 1) * (column + 1)
        for row in range(rows)
        for column in range(columns)
    )


def print_cost(rate, *, rows=17, columns=23):
    return sum(
        rate * (row + column + 1)
        for row in range(rows)
        for column in range(columns)
    )


def selected_columns(rows, columns, stride):
    count = 7
    for row in range(rows):
        for column in range(0, columns, stride):
            count += 1
    return count


def band_cost(first, stop, columns):
    cost = 0
    for row in range(first, stop):
        for column in range(columns):
            cost += row - column
    return cost


def cases():
    calls = []
    for fn in (grid_weight, generated_weight):
        calls.extend([
            (fn, (19, 20), {}),
            (fn, (16, 24), {}),
            (fn, (11, 35), {}),
            (fn, (384, 0), {}),
            (fn, (385, 0), {}),
            (fn, (0, 10**12), {}),
        ])
    calls.extend([
        (print_cost, (2,), {}),
        (print_cost, (10**9,), {"rows": 1, "columns": 3}),
        (selected_columns, (20, 39, 2), {}),
        (selected_columns, (385, 1, 1), {}),
        (selected_columns, (0, 0, 0), {}),
        (selected_columns, (385, 0, 0), {}),
        (band_cost, (-10, 10, 20), {}),
        (band_cost, (10**9, 10**9 + 3, 2), {}),
    ])
    return calls

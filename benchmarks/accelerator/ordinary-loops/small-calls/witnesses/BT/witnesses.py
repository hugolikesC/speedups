"""Count possible straight wire runs between terminals on a rectangular grid.

One entry represents an unordered pair of distinct terminals in a single
row or column. At (x, y) there are x earlier terminals to the left and y
below. Counting only those directions records each possible run once.
"""


def wire_runs(columns, rows):
    entries = 0
    for x in range(columns):
        for y in range(rows):
            entries += x + y
    return entries


def _by_endpoints(columns, rows):
    # Choose two columns in each row, then two rows in each column.
    horizontal = rows * (columns * (columns - 1) // 2)
    vertical = columns * (rows * (rows - 1) // 2)
    return horizontal + vertical


def witnesses():
    calls = [
        ((10_000_000, 10_000_000), {}),
        ((9_999_999, 10_000_001), {}),
        ((10_000_001,), {"rows": 10_000_002}),
        ((9_999_998,), {"rows": 9_999_997}),
        ((), {"rows": 10_000_003, "columns": 9_999_991}),
        ((), {"columns": 10_000_007, "rows": 9_999_989}),
    ]
    return [(wire_runs, args, kwargs, _by_endpoints(*args, **kwargs))
            for args, kwargs in calls]

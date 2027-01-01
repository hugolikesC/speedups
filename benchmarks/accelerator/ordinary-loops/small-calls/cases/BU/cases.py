"""Weighted scans of rectangular and stepped light panels.

A large gain need not imply a large grid. Fixed widths may live only in a
generator's code, even two generators deep. Two small signed endpoints can
also hide a wide span. An empty outer loop never evaluates the inner range.
"""


def grid(rows, columns, gain):
    score = 0
    for row in range(rows):
        for column in range(columns):
            score += (row + 1) * (column + 1) * gain
    return score


def strip(rows, gain):
    return sum((row + column + 1) * gain
               for row in range(rows)
               for column in range(512))


def frames(count, rows):
    return sum(
        sum((frame + 1) * (row + 1) * (pixel + 1)
            for row in range(rows)
            for pixel in range(1024))
        for frame in range(count)
    )


def centered(rows, left, right):
    return sum((column - row) ** 2
               for row in range(rows)
               for column in range(left, right))


def staircase(rows, pitch):
    """Scan each step from its right edge and weight by visit order."""
    score = 0
    for row in range(rows):
        for visit, column in enumerate(range(row, -1, -pitch), 1):
            score += visit * (column + 1)
    return score


def cases():
    return [
        (grid, (1, 383, 1), {}),
        (grid, (12, 32, -3), {}),
        (grid, (7, 55), {"gain": 2}),
        (grid, (385, 0, 9), {}),
        (grid, (1, 2, 10**12), {}),
        (grid, (0, None, 3), {}),
        (strip, (1, 2), {}),
        (strip, (0, 10**9), {}),
        (strip, (3,), {"gain": -1}),
        (frames, (1, 1), {}),
        (frames, (2,), {"rows": 2}),
        (frames, (0, None), {}),
        (frames, (1, None), {}),
        (centered, (1, -192, 192), {}),
        (centered, (1, -192, 193), {}),
        (centered, (2, 10**9, 10**9 + 1), {}),
        (staircase, (27, 1), {}),
        (staircase, (28, 1), {}),
        (staircase, (0, 0), {}),
        (staircase, (1, 0), {}),
    ]

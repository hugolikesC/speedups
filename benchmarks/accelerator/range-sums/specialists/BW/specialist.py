"""Exact round-trip travel for the triangular stair-panel layout."""


def solve(bounds, expr):
    columns = bounds[0][0]
    linear = expr[1]
    # Across the triangle the column indices sum to twice the row indices.
    weight = 2 * linear[1][1] + linear[2][1]
    return columns * (columns + 1) * (3 * expr[2] + (columns - 1) * weight) // 6

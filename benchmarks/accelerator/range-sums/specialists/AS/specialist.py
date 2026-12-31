"""Exact pixel count for the concentric diamond inlay pattern."""


def solve(bounds, expr):
    """Sum the four copies of a quadrant with one extra slot per ring."""
    n = bounds[0][0]
    if not n:
        return 0
    _, copies, (_, width, height) = expr
    w, h = width[1], height[1]
    if n == 1:
        return copies * w * h
    dx, dy = width[2][1], height[2][1]

    # In coordinates j = slot and k = ring - slot, the domain is
    # j, k >= 0 and j+k < n. The weights 1, j (or k), jk sum to
    # C(n+1, 2), C(n+1, 3), C(n+1, 4). Factor out n*(n+1)/24.
    cross = w * dy + h * dx
    factor = 12 * w * h + (n - 1) * (4 * cross + (n - 2) * (dx * dy))
    return copies * n * (n + 1) * factor // 24

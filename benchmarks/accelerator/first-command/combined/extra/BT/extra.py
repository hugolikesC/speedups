"""Tray reinforcement and dispatch planning for a grocery packing line.

Long horizons extrapolate the same size increments and bay spacing.
"""

from random import Random as _Random


def _trays(seed):
    draw = _Random(seed)
    width = draw.randint(67, 188)
    depth = draw.randint(27, 103)
    grams = 50 * draw.randint(1, 8)
    limit = 100 * draw.randint(35, 120)
    return width, depth, grams, limit


def curve(seed, n):
    """Sum bottom pad area in square millimetres across trial tray sizes."""
    width, depth, grams, limit = _trays(seed)
    # Tray x holds (x + 1)(x + 2) packs. The load limit includes equality.
    cells = ("*", ("+", "x", 1), ("+", "x", 2))
    layers = ("if", ">=", grams, 3 * grams, 2 * grams - limit, 2, 1)
    return n, ("*", ("*", width * depth, cells), layers)


def curve_direct(seed, n):
    """Cut a second full pad when the packed load reaches the threshold."""
    width, depth, grams, limit = _trays(seed)
    total = 0
    for rows in range(1, n + 1):
        columns = rows + 1
        area = (columns * width) * (rows * depth)
        total += area
        if rows * columns * grams >= limit:
            total += area
    return total


def _dispatch(seed):
    draw = _Random(seed)
    packs = draw.randint(4, 40)
    increment = draw.randint(1, 7)
    capacity = draw.choice((12, 16, 20, 24, 30, 36))
    distance = draw.randint(3, 15)
    spacing = draw.randint(2, 5)
    return packs, increment, capacity, distance, spacing


def rounded(seed, n):
    """Sum trolley travel in metres to successively larger orders down an aisle."""
    packs, increment, capacity, distance, spacing = _dispatch(seed)
    # Each order has its own bay. A partly loaded trolley still returns.
    offset = packs + capacity - 1
    costs = (0, 0, 2 * distance, 0, 2 * spacing, 0, 0, 0, 0, 0)
    return n, increment, offset, capacity, costs


def rounded_direct(seed, n):
    """Count full trips and a possible final trip separately for each bay."""
    packs, increment, capacity, distance, spacing = _dispatch(seed)
    total = 0
    for _ in range(n):
        loads, leftover = divmod(packs, capacity)
        if leftover:
            loads += 1
        total += loads * (distance + distance)
        distance += spacing
        packs += increment
    return total

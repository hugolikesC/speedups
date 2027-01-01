"""Range targets can overwrite parameters, carry values or change roles."""


def shelf_load(n):
    total = 0
    for i in range(n):
        total += 2 * i + 3
    return total


def shifted_load(n, offset):
    total = 0
    for i in range(n):
        slot = i
        i += offset
        total += (slot + 1) * i
    return total


def route_summary(n, i=-1):
    """An empty route leaves the supplied position untouched."""
    total = 0
    for i in range(n):
        total += 2 * i + 3
    return total, i


def outstanding_work(n):
    total = 0
    for i in range(n):
        n -= 1
        total += (i + 1) * n
    return total


def squared_jumps(n, previous):
    total = 0
    for i in range(n):
        previous, i = i, i - previous
        total += i * i
    return total


def empty_bins(n, stock):
    bins = stock
    total = 0
    for i in range(n):
        stock = bins[i]
        total += stock
        bins[i] = 0
    return total


def panel_cursor(rows, width):
    total = 0
    for i in range(rows):
        base = i * width
        for i in range(width):
            total += base + i
    return total, i


def cases():
    for n in (0, 1, 6):
        yield shelf_load, (n,), {}

    yield shifted_load, (5, -2), {}
    yield shifted_load, (3,), {"offset": 0.5}
    yield shifted_load, (0, None), {}
    yield shifted_load, (1, None), {}

    yield route_summary, (0,), {}
    yield route_summary, (), {"n": -1, "i": 8}
    yield route_summary, (3, 8), {}
    for n in (-1, 1, 2, 8):
        yield outstanding_work, (n,), {}

    yield squared_jumps, (6, -3), {}
    yield squared_jumps, (4,), {"previous": 7}
    yield squared_jumps, (0, None), {}
    yield squared_jumps, (2, None), {}

    yield empty_bins, (3, [8, 2, 5, 9]), {}
    yield empty_bins, (2,), {"stock": [2, None, 7]}
    yield empty_bins, (3, [4, 6]), {}
    yield empty_bins, (0, []), {}

    # An empty inner loop preserves the outer index. Zero rows leave it unbound.
    yield panel_cursor, (3, 5), {}
    yield panel_cursor, (5, 0), {}
    yield panel_cursor, (2, -1), {}
    yield panel_cursor, (0, 3), {}

"""Small loop totals with dependent endpoints and filtered pairs."""


def frame_cost(n):
    total = 0
    for i in range(n):
        total += 4 * i + 6
    return total


def squared_separations(n):
    total = 0
    for i in range(n):
        for j in range(i):
            total += (i - j) * (i - j)
    return total


def tapered_rows(n, inset, aisle):
    """A wider inset can leave the last rows completely empty."""
    total = 0
    for i in range(n):
        for j in range(i + inset, n - i):
            if j >= 0 and j != aisle:
                if i + j < n - 1:
                    total += 2 * i + j + 1
    return total


def sample_sweep(n, stride, visited):
    total = 0
    for i in range(n - 1, -1, -1):
        for j in range(i, -1, -stride):
            visited.append((i, j))
            total += i + 2 * j
    return total


def interval_rates(n, earliest, latest):
    total = 0
    for i in range(n):
        for j in reversed(range(i + 1)):
            if j == i:
                continue
            if earliest <= j and i <= latest:
                total += (i * i + j + 1) // (i - j)
    return total


def bridge_tolls(n, gap, blocked):
    total = 0
    for i in range(n):
        if i != blocked:
            for j in range(i + gap, n):
                if j != blocked and j > i:
                    total += 3 * (j - i) + 2
    return total


def cases():
    for n in (0, 1, 8):
        yield frame_cost, (n,), {}
    for n in (-2, 0, 1, 2, 17):
        yield squared_separations, (n,), {}

    yield tapered_rows, (9, 0, 4), {}
    yield tapered_rows, (8, -2), {"aisle": 0}
    yield tapered_rows, (7, 3, 3), {}
    yield tapered_rows, (6, 6, 2), {}

    yield sample_sweep, (6, 1, []), {}
    yield sample_sweep, (7, 3), {"visited": [(9, 9)]}
    yield sample_sweep, (5, -1, []), {}
    # An invalid inner step is only evaluated when an outer row exists.
    yield sample_sweep, (0, 0, []), {}
    yield sample_sweep, (1, 0, []), {}
    yield sample_sweep, (4, 1.5, []), {}

    yield interval_rates, (1, 0, 0), {}
    yield interval_rates, (8, 0, 8), {}
    yield interval_rates, (10, 3, 7), {}
    yield interval_rates, (6, 4, 2), {}

    yield bridge_tolls, (9, 1, 4), {}
    yield bridge_tolls, (7, -1, 0), {}
    yield bridge_tolls, (8,), {"gap": 3, "blocked": 7}
    yield bridge_tolls, (4, 8, -1), {}

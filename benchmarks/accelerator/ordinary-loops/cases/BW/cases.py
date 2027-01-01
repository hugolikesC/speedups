"""Parameters, coordinates and running totals that share common short names."""


def stair_length(n):
    total = 0
    for i in range(n):
        total += 7 + 2 * i
    return total


def line_samples(n, x, y, p0, p1):
    sum = 0
    for i in range(n):
        sum += p0 * (x + i) + p1 * y
    return sum


def row_cost(p0, p1, n, h):
    x = 0
    for y in range(p0, p1):
        x += n * y + h
    return x


def panel_weights(x, y, p0, sum):
    total = 0
    for n in range(x):
        for h in range(y):
            total += sum + p0 * n + h
    return total


def interval_squares(x, n, p0):
    sum = 0
    for x in range(x, n):
        sum += (x - p0) ** 2
    return sum


def short_rows(n, h, p0):
    total = 0
    for n in range(n):
        # Each new row reads the previous row's last column as its bound.
        for h in range(h):
            total += p0 + n + h
    return total


def rising_price(n, p0, p1):
    sum = 0
    for x in range(n):
        p0 = p0 + x * p1
        sum += p0
    return sum


def radio_coverage(n, range):
    total = 0
    for x in range(n):
        total += x * range
    return total


def last_tick(n, p0):
    x = 0
    for x in range(n):
        x += p0
    return x


def cases():
    yield stair_length, (0,), {}
    yield stair_length, (7,), {}
    yield line_samples, (5, 8, -2, 3, 4), {}
    yield line_samples, (3,), {"y": 11, "p1": -2, "p0": 5, "x": -7}
    yield line_samples, (1, -4, 3, -2, 7), {}
    yield row_cost, (-2, 4, 5, 7), {}
    yield row_cost, (4, 4, 0, 2), {}
    yield row_cost, (2, 8), {"h": -3, "n": 2}
    yield panel_weights, (4, 3, -2, 8), {}
    yield panel_weights, (2, 5), {"sum": -6, "p0": 3}
    yield panel_weights, (7, 0, 4, 15), {}
    yield interval_squares, (-3, 2, 1), {}
    yield interval_squares, (2, 8), {"p0": -3}
    yield interval_squares, (9, 4, 7), {}
    yield short_rows, (6, 4, 2), {}
    yield short_rows, (3, 1, -5), {}
    yield short_rows, (3, 0, 1), {}
    yield rising_price, (6, 3, 2), {}
    yield rising_price, (5, 12, -1), {}
    yield rising_price, (0, 1, 1), {}
    yield radio_coverage, (4, 12), {}
    yield radio_coverage, (0,), {"range": 3}
    yield last_tick, (7, 23), {}
    yield last_tick, (0, -8), {}

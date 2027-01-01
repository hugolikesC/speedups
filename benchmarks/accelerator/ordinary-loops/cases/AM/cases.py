"""A loop's range name can refer to a parameter, a local, or a bound method."""


def ramp_lights(n):
    total = 0
    for i in range(n):
        total += 3 * i + 2
    return total


def row_prices(n, range=range):
    total = 0
    for i in range(n):
        total += 10 + i
    return total


def padded_samples(n, range=bytearray):
    total = 0
    for i in range(n):
        total += (i + 2) * (i + 2)
    return total


def blank_panel(rows, columns, *, range=bytes):
    # A blank byte buffer supplies zeros at every position.
    total = 0
    for i in range(rows):
        for j in range(columns):
            total += 1 + i + 2 * j
    return total


def box_stats(units, capacity):
    # The two values are full boxes and remaining pieces.
    range = divmod
    total = 0
    for i in range(units, capacity):
        total += i * i
    return total


def invoice(batches, index):
    # Extract one batch even when it contains no items.
    range = batches.pop
    total = 0
    for i in range(index):
        total += 2 * i + 1
    return total


def remaining_capacity(n):
    # Assigning the name in the loop makes even its first use local.
    total = 0
    for i in range(n):
        range = n - i
        total += range
    return total


def slice_limits(n, step):
    # Normalized start, stop and stride are three values, even for an empty slice.
    total = 0
    for i in slice(None, None, step).indices(n):
        total += i * i
    return total


def cases():
    yield ramp_lights, (0,), {}
    yield ramp_lights, (8,), {}
    yield row_prices, (4,), {}
    yield row_prices, (0, 5), {}
    yield row_prices, (4,), {"range": None}
    yield row_prices, (3,), {"range": [1, 2, 3]}
    yield padded_samples, (5,), {}
    yield padded_samples, (-1,), {}
    yield padded_samples, (0,), {"range": False}
    yield blank_panel, (3, 4), {}
    yield blank_panel, (0, -1), {}
    yield blank_panel, (1, -1), {}
    yield blank_panel, (-2, 0), {}
    yield blank_panel, (0, 0), {"range": 0}
    yield box_stats, (17, 5), {}
    yield box_stats, (0, 6), {}
    yield box_stats, (7, 7), {}
    yield box_stats, (3, 0), {}
    yield invoice, ([[5, 2, 5], [8]], 0), {}
    yield invoice, ([[6], []], -1), {}
    yield invoice, ([[2], [9, 4], [7]], 1), {}
    yield invoice, ([[2], 4], 1), {}
    yield invoice, ([[3]], 1), {}
    yield remaining_capacity, (0,), {}
    yield remaining_capacity, (6,), {}
    yield slice_limits, (0, 2), {}
    yield slice_limits, (8, -2), {}
    yield slice_limits, (5, 0), {}

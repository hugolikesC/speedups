"""Totals with changing prices, dimensions and local bindings."""


def fixed_run(n):
    total = 0
    for i in range(n):
        total += 4 * i + 3
    return total


def volume_discount(n, rate):
    total = 0
    for i in range(n):
        total += rate * (i + 1)
        rate -= 1
    return total


def panel_cost(rows, columns, price, pack):
    price = price // pack
    total = 0
    for i in range(rows):
        for j in range(columns):
            total += price * (i + j + 1)
    return total


def seating_income(rows, seats, price):
    total = 0
    for i in range(rows):
        price = price + i
        for j in range(seats):
            total += price + j
    return total


def tapering_strips(rows, width):
    total = 0
    for i in range(rows):
        for j in range(width):
            # The next strip is narrower. This range already exists.
            if j == 0:
                width -= 1
            total += (i + 1) * (width + j)
    return total


def stripe_cost(rows, width, dark, light):
    total = 0
    for i in range(rows):
        for j in range(width):
            total += dark * (i + j + 1)
            dark, light = light, dark
    return total


def batch_shares(rows, columns, remaining):
    total = 0
    for i in range(rows):
        for j in range(columns):
            count = remaining[0]
            remaining[0] = count - 1
            total += (i + 1) * (j + 1) // count
    return total


def cases():
    yield fixed_run, (8,), {}
    yield fixed_run, (0,), {}
    yield volume_discount, (1, 5), {}
    yield volume_discount, (7, 5), {}
    yield volume_discount, (4,), {"rate": 0}
    yield panel_cost, (2, 5, 23, 4), {}
    yield panel_cost, (3, 2, -7, 2), {}
    # Price conversion happens even when neither loop body runs.
    yield panel_cost, (0, 5, 21, 0), {}
    yield panel_cost, (2, 0, 17, 0), {}
    yield seating_income, (1, 3, 10), {}
    yield seating_income, (5, 3, 10), {}
    yield seating_income, (5, 0, 10), {}
    yield tapering_strips, (1, 4), {}
    yield tapering_strips, (5, 4), {}
    yield tapering_strips, (3, 1), {}
    yield tapering_strips, (2, 0), {}
    yield stripe_cost, (3, 4, 7, 2), {}
    yield stripe_cost, (3, 5, 7, 2), {}
    yield stripe_cost, (4, 1), {"dark": 0, "light": 3}
    yield batch_shares, (2, 3, [6]), {}
    yield batch_shares, (2, 3, [4]), {}
    yield batch_shares, (1, 1, [0]), {}
    yield batch_shares, (3, 0, [0]), {}

"""Opening balances, signed adjustments and final settlement steps."""


def cable_used(n):
    total = 0
    for i in range(n):
        total += 2 * i + 3
    return total


def stock_change(n):
    total = 0
    for i in range(n):
        total -= 2 * i + 3
    return total


def delivery_bill(n):
    total = 17
    for i in range(n):
        total += 2 * i + 3
    return total


def credit_left(n, opening, rebate):
    total = opening
    for i in range(n):
        total -= 3 * (i + 1) - rebate
    return total


def net_proceeds(n, setup, fee):
    total = -setup
    for i in range(n):
        total += (i + 1) * (i + 2)
        total -= fee
    return total


def rolls_needed(n, length):
    total = 0
    for i in range(n):
        total += 2 * i + 3
    return (total + length - 1) // length


def average_load(n):
    total = 0
    for i in range(n):
        total += 2 * i + 3
    return total / n


def remaining_crates(rows, columns, opening, pack):
    total = opening
    for i in range(rows):
        for j in range(columns):
            total -= i + j + 1
    return divmod(total, pack)


def replenish(n, stock):
    total = stock[0]
    for i in range(n):
        total -= 2 * i + 3
    stock[0] = max(0, total)
    return max(0, -total)


def cases():
    # Matched loop bodies isolate the update sign, opening and return.
    for n in (0, 1, 6):
        yield cable_used, (n,), {}
        yield stock_change, (n,), {}
        yield delivery_bill, (n,), {}
        yield rolls_needed, (n, 7), {}
        yield average_load, (n,), {}
    yield credit_left, (-2, 43, 3), {}
    yield credit_left, (5, -11, 0), {}
    yield credit_left, (5,), {"opening": 20, "rebate": 13}
    yield credit_left, (4, 17.5, 3), {}
    yield net_proceeds, (0, 29, 2), {}
    yield net_proceeds, (7, 29, 2), {}
    yield net_proceeds, (3, 10, 8), {}
    # Settlement still runs after an empty loop.
    yield rolls_needed, (0, 0), {}
    yield rolls_needed, (4, 0), {}
    yield remaining_crates, (0, 3, 31, 8), {}
    yield remaining_crates, (4, 0, -3, 8), {}
    yield remaining_crates, (4, 3, 28, 8), {}
    yield remaining_crates, (4, 3, 65, 8), {}
    yield remaining_crates, (3, 0, 31, 0), {}
    yield replenish, (6, [9]), {}
    yield replenish, (6, [84]), {}
    yield replenish, (0, [-5]), {}

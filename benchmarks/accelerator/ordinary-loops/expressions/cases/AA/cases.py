"""Test when an initial quantity and its increment can safely share a value."""


def shelf_stock(days, opening, delivery):
    total = 0
    stock = opening
    for day in range(days):
        stock += delivery
        total += stock
    return total


def fixed_lot(days, lot):
    total = 0
    stock = lot
    for day in range(days):
        total += stock
        stock += lot
    return total


def growing_lot(days, lot, change):
    total = 0
    stock = lot
    for day in range(days):
        total += stock
        stock += lot
        lot += change
    return total


def machine_hours(days, rate, adjustment):
    total = 0
    hours = rate
    for day in range(days):
        rate -= adjustment
        hours += rate
        total += hours
    return total


def doubling_trials(rounds, initial):
    total = 0
    trials = initial
    for turn in range(rounds):
        trials += trials
        total += trials
    return total


def full_loads(days, units, capacity, loss):
    total = 0
    size = capacity
    for day in range(days):
        total += units // size
        size -= loss
    return total


def queued_items(days, initial, delivery):
    total = 0
    queue = initial
    for day in range(days):
        queue += delivery
        total += len(queue)
    return total


def cases():
    yield shelf_stock, (127, 11, 4), {}
    yield shelf_stock, (23, 70), {"delivery": -2}
    yield shelf_stock, (0, 10, None), {}
    yield shelf_stock, (1, 10, None), {}
    yield shelf_stock, (3, 1, 0.5), {}
    yield fixed_lot, (17, 3), {}
    yield growing_lot, (17, 3, 0), {}
    yield growing_lot, (17, 3, 1), {}
    yield growing_lot, (6, 14), {"change": -2}
    yield machine_hours, (6, 14, 2), {}
    yield machine_hours, (8, 0, -2), {}
    yield machine_hours, (1, 9, 1), {}
    yield doubling_trials, (0, 2), {}
    yield doubling_trials, (1, 2), {}
    yield doubling_trials, (8, 2), {}
    yield full_loads, (4, 35, 8, 2), {}
    yield full_loads, (5, 35, 8, 2), {}
    yield full_loads, (0, 35, 0, 1), {}
    yield full_loads, (3, 35, 5, 1), {}
    # Equal list contents and a single shared list behave differently under +=.
    yield queued_items, (5, [1, 2], [1, 2]), {}
    shared = [1, 2]
    yield queued_items, (5, shared), {"delivery": shared}
    yield queued_items, (3, [4], [6, 7]), {}
    yield queued_items, (1, [3], None), {}

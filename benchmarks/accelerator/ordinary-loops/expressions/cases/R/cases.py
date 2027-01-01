"""Check whether a condition controls a running quantity or its contribution."""


def daily_stock(days, opening, change):
    total = 0
    stock = opening
    for day in range(days):
        stock += change
        total += stock
    return total


def delayed_deliveries(days, opening, change, start):
    # Storage is charged even before shipments begin.
    total = 0
    stock = opening
    for day in range(days):
        if day >= start:
            stock += change
        total += stock
    return total


def delayed_billing(days, opening, change, start):
    # Shipments begin immediately, including during the free period.
    total = 0
    stock = opening
    for day in range(days):
        stock += change
        if day >= start:
            total += stock
    return total


def morning_balances(days, opening, deposit, holiday):
    total = 0
    balance = opening
    for day in range(days):
        total += balance
        if day != holiday:
            balance += deposit
    return total


def unused_storage(days, initial, reserved, growth, block):
    # Usage rises every day. Buy extra capacity only when needed.
    total = 0
    used = initial
    capacity = reserved
    for day in range(days):
        used += growth
        if used > capacity:
            capacity += block
        total += capacity - used
    return total


def per_worker_quota(hours, workers, leaving, departure, items):
    total = 0
    crew = workers
    for hour in range(hours):
        if hour == departure:
            crew -= leaving
        total += items // crew
    return total


def cases():
    for days, opening, change, start in (
        (0, 5, 3, 0),
        (1, 7, 2, 1),
        (8, 10, 3, 0),
        (8, 10, 3, 4),
        (51, 160, -2, 17),
        (257, 6, 1, 256),
        (257, 6, 1, 257),
    ):
        yield daily_stock, (days, opening, change), {}
        yield delayed_deliveries, (days, opening, change), {"start": start}
        yield delayed_billing, (days, opening, change), {"start": start}

    for holiday in (0, 4, 8, 9):
        yield morning_balances, (9, 80, 5, holiday), {}
    yield unused_storage, (8, 2, 8, 2, 6), {}
    yield unused_storage, (7, 5, 5, 1, 7), {}
    yield unused_storage, (211, 0, 10, 3, 10), {}

    # A departure outside the shift cannot cause division by zero.
    for departure in (0, 5, 11, 12):
        yield per_worker_quota, (12, 4, 1, departure, 24), {}
        yield per_worker_quota, (12, 4, 4, departure, 24), {}

    # An unused change need not even support addition.
    yield delayed_deliveries, (6, 9, None, 6), {}
    yield delayed_deliveries, (6, 9, None, 5), {}
    yield delayed_billing, (6, 9, None, 6), {}

"""Range arguments are evaluated before the index and running values change."""


def daily_balance(n, opening, change):
    total = 0
    balance = opening
    for day in range(n):
        total += balance
        balance += change
    return total


def pickup_costs(first, stop, interval, discount):
    # The route uses the initial interval even when the fee falls to zero.
    total = 0
    stock = first
    fee = interval
    for stop_id in range(stock, stop, fee):
        total += stock * fee + stop_id
        stock -= 1
        fee -= discount
    return total


def clearance_cost(opening, price):
    total = 0
    remaining = opening
    for day in range(remaining):
        remaining -= 1
        total += remaining * price
    return total


def metered_charge(meter, stop, step):
    # The first range reads the parameter. The charge reads the current index.
    return sum((meter + 1) * step for meter in range(meter, stop, step))


def route_fares(station, terminal, rate):
    return sum(
        (destination - station) * rate
        for station in range(station, terminal)
        for destination in range(station + 1, terminal + 1)
    )


def full_boxes(first, limit, capacity):
    return sum((limit - count) // capacity for count in range(first, limit))


def revised_prices(opening, stop, adjustment):
    # Each new index overwrites the previous adjusted price.
    total = 0
    price = opening
    for price in range(price, stop):
        price += adjustment
        total += price
    return total


def record_readings(reading, stop, log):
    total = 0
    for reading in range(reading, stop):
        log.append(reading)
        total += reading
    return total, reading


def cases():
    yield daily_balance, (7, 10, -3), {}
    yield daily_balance, (0, 4, 2), {}
    yield pickup_costs, (3, 18, 3, 1), {}
    yield pickup_costs, (6, -5, -2, 1), {}
    yield pickup_costs, (3, 3, 0, 1), {}
    yield pickup_costs, (4, 1, 2, 1), {}
    yield clearance_cost, (9,), {"price": 4}
    yield clearance_cost, (-2, 3), {}
    yield metered_charge, (2, 14, 3), {}
    yield metered_charge, (), {"meter": 7, "stop": -4, "step": -3}
    yield metered_charge, (7, 7, -2), {}
    yield metered_charge, (5, 1, 0), {}
    yield metered_charge, (5, 1.5, 1), {}
    yield route_fares, (2, 8, 3), {}
    yield route_fares, (8, 2, 3), {}
    yield full_boxes, (2, 15, 4), {}
    yield full_boxes, (4, 4, 0), {}
    yield full_boxes, (3, 4, 0), {}
    yield revised_prices, (3, 9, 2), {}
    yield revised_prices, (5, 5, -3), {}
    yield record_readings, (-2, 4, []), {}
    yield record_readings, (9, 4), {"log": [2]}

"""Check when running values first become available and when a read must fail."""


def daily_stock(days, opening, delivery):
    total = 0
    stock = opening
    for day in range(days):
        total += stock
        stock += delivery
    return total


def reserve_gap(days, opening, delivery):
    total = 0
    stock = opening
    reserve = stock
    for day in range(days):
        stock += delivery
        total += stock - reserve
        reserve -= 1
    return total


def schedule_cost(days, lead):
    # The loop target has no value at setup, even for an empty schedule.
    total = 0
    deadline = day + lead
    for day in range(days):
        total += deadline
        deadline += 1
    return total


def meter_cost(days, initial, usage, resume):
    total = 0
    reading = closing if resume else initial
    closing = initial
    for day in range(days):
        total += reading - closing
        reading += usage
        closing += 1
    return total


def carry_charge(days, opening, step, cutoff):
    total = 0
    load = opening
    for day in range(days):
        if load > cutoff:
            total += previous
        previous = load
        load += step
    return total


def estimate(days, initial, step, grace):
    # The filter reads the previous rate unless the first test short-circuits.
    return sum(rate for day in range(days)
               if day < grace or rate > 0
               for rate in (initial + day * step,))


def log_readings(days, opening, step, audit):
    total = 0
    meter = opening
    for day in range(days):
        audit.append(meter)
        if meter >= 0:
            last_valid = meter
        total += last_valid
        meter += step
    return total


def cases():
    for days in (0, 1, 17):
        yield daily_stock, (days, 4, 3), {}
        yield reserve_gap, (days, 4, 3), {}
        yield schedule_cost, (days, 2), {}
        for resume in (False, True):
            yield meter_cost, (days, 5, 4), {"resume": resume}
    for cutoff in (3, 4, 8, 30):
        yield carry_charge, (7, 4, 2, cutoff), {}
    yield carry_charge, (0, 4, 2, 3), {}
    for days in (0, 6):
        for grace in (0, 1, 4):
            yield estimate, (days, 3, -2), {"grace": grace}
        for opening, step in ((-1, 1), (0, -1), (4, -1), (3, -2)):
            yield log_readings, (days, opening, step), {"audit": []}

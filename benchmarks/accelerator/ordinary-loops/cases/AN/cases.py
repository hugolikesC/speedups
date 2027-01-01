"""Small totals where numeric equality alone can hide a type change."""


def tier_points(n):
    total = 0
    for i in range(n):
        total += i * i + 3 * i + 2
    return total


def add_on_units(n, rush, packaging):
    total = 0
    for i in range(n):
        total += rush * (i + 1) + packaging
    return total


def inspections(n, cutoff):
    total = False
    for i in range(n):
        total += True if i < cutoff else False
    return total


def meter_fee(n):
    total = 0
    for i in range(n):
        total += 0.1
    return total


def step_charge(n, rate):
    total = 0.0
    for i in range(n):
        total += rate * (2 * i + 1)
    return total


def ramp_fee(n, free_steps):
    total = 0
    for i in range(n):
        total += 0.0 if i < free_steps else i
    return total


def page_number_sum(n, capacity):
    total = 0
    for i in range(n):
        total += i // capacity + 1
    return total


def booth_cost(rows, columns, surcharge):
    total = 0
    for i in range(rows):
        for j in range(columns):
            total += (i + 1) * (j + 1) + surcharge
    return total


def cases():
    yield tier_points, (12,), {}
    yield tier_points, (False,), {}
    yield tier_points, (True,), {}
    yield tier_points, (3.0,), {}
    yield tier_points, (0.0,), {}
    yield add_on_units, (7, True, False), {}
    yield add_on_units, (7, 1, 0.0), {}
    yield add_on_units, (7,), {"rush": False, "packaging": True}
    yield add_on_units, (0, True, 0.25), {}
    yield inspections, (0, True), {}
    yield inspections, (8, False), {}
    yield inspections, (8, 2.5), {}
    yield meter_fee, (0,), {}
    yield meter_fee, (10,), {}
    yield meter_fee, (57,), {}
    yield step_charge, (0, 1), {}
    yield step_charge, (5, True), {}
    yield step_charge, (11,), {"rate": -0.1}
    # Waiving step zero preserves the amount but promotes the total.
    yield ramp_fee, (7, False), {}
    yield ramp_fee, (7, True), {}
    yield ramp_fee, (7, 1.5), {}
    yield page_number_sum, (9, True), {}
    yield page_number_sum, (9, False), {}
    yield page_number_sum, (0, False), {}
    yield page_number_sum, (9, 3.0), {}
    yield page_number_sum, (9, 0.0), {}
    yield page_number_sum, (9, 2.5), {}
    yield booth_cost, (3, True, False), {}
    yield booth_cost, (3, 4, 0.1), {}
    # The inner range is constructed only when a row is visited.
    yield booth_cost, (False, 2.0, 1), {}
    yield booth_cost, (True, 2.0, 1), {}

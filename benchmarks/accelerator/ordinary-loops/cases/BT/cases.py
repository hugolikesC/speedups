"""Check operand values, short-circuiting and numeric types in loop totals."""


def bench_seats(n):
    total = 0
    for i in range(n):
        total += 8 + 2 * i
    return total


def loyalty_points(n, upgrade, bonus):
    total = 0
    for i in range(n):
        total += (i >= upgrade and bonus) or (i + 1)
    return total


def closed_hours(n, opening, closing):
    total = 0
    for i in range(n):
        total += not (opening <= i < closing)
    return total


def meter_units(n, baseline, ticks):
    total = 0
    for i in range(n):
        total += (i - baseline) / ticks
    return total


def meter_steps(n, baseline, ticks):
    total = 0
    for i in range(n):
        total += (i - baseline) // ticks
    return total


def pooled_credit(n, start, crew):
    total = 0
    for i in range(n):
        total += (i >= start and (i - start) / crew) or 1
    return total


def complete_trays(n, capacity):
    total = 0
    for i in range(n):
        total += capacity and (i + 1) // capacity
    return total


def packs_used(n, pack_size):
    total = 0
    for i in range(n):
        total += 1 / pack_size
    return total


def cases():
    yield bench_seats, (0,), {}
    yield bench_seats, (9,), {}
    yield loyalty_points, (6, 2, 7), {}
    yield loyalty_points, (6, 2), {"bonus": 0}
    yield loyalty_points, (6, 2, -3), {}
    yield loyalty_points, (6, 2, 7.0), {}
    yield loyalty_points, (6, 2, []), {}
    yield loyalty_points, (6, 6, [7]), {}
    yield loyalty_points, (6, 5, [7]), {}
    yield closed_hours, (12, 3, 9), {}
    yield closed_hours, (12, 7, 7), {}
    yield meter_units, (4, 1, 2), {}
    yield meter_steps, (4, 1, 2), {}
    yield meter_units, (3, 1, 1), {}
    yield meter_steps, (3, 1, 1), {}
    yield meter_units, (3, 1), {"ticks": -2}
    yield meter_steps, (3, 1), {"ticks": -2}
    yield meter_units, (0, 1, 0), {}
    yield meter_steps, (0, 1, 0), {}
    yield meter_units, (1, 1, 0), {}
    yield meter_steps, (1, 1, 0), {}
    yield pooled_credit, (2, 2, 0), {}
    yield pooled_credit, (3, 2, 0), {}
    yield pooled_credit, (3, 2, 2), {}
    yield pooled_credit, (4, 2, 2), {}
    yield complete_trays, (7, 3), {}
    yield complete_trays, (7, 3.0), {}
    yield complete_trays, (7, 0), {}
    yield complete_trays, (7, 0.0), {}
    yield complete_trays, (7, False), {}
    yield complete_trays, (7, True), {}
    yield complete_trays, (7, []), {}
    yield packs_used, (10, 10), {}
    yield packs_used, (1, 1), {}

"""Compatibility checks for consecutive totals and work after a range loop."""


def square_layers(n):
    total = 0
    for i in range(n):
        total += (2 * i + 1) * (2 * i + 1)
    return total


def service_bill(n, rebates):
    total = 0
    for i in range(n):
        total += 7 * (i + 1)
    total += 3
    for i in range(rebates):
        total -= 2 * i + 1
    return total


def packed_weight(n):
    total = 0
    for i in range(n):
        total += i + 1
    # Each two-kilo crate holds up to six kilos of contents.
    n = (total + 5) // 6
    for i in range(n):
        total += 2
    return total


def record_rounds(n, playoffs, ledger):
    total = 0
    i = -1
    for i in range(n):
        total += i + 1
    ledger[0] = total
    for i in range(playoffs):
        total += 3 * (i + 1)
    # The latest round number survives an empty second schedule.
    ledger[1] = total
    return total, i + 1


def pooled_share(n, people):
    total = 0
    for i in range(n):
        total += 5 * (i + 1)
    total /= people
    return total


def stock_check(n, stock):
    total = 0
    for i in range(n):
        total += 2 * i + 1
    if total > stock:
        return "short", total - stock
    if total == stock:
        return None
    return stock - total


def first_full_day(n, capacity):
    total = 0
    for i in range(n):
        total += i + 1
        if total >= capacity:
            return i + 1, total - capacity
    return None


def cases():
    yield square_layers, (0,), {}
    yield square_layers, (-3,), {}
    yield square_layers, (9,), {}
    yield square_layers, (), {"n": 6}
    yield service_bill, (0, 3), {}
    yield service_bill, (4, 0), {}
    yield service_bill, (5,), {"rebates": 2}
    yield packed_weight, (0,), {}
    yield packed_weight, (3,), {}
    yield packed_weight, (4,), {}
    yield packed_weight, (11,), {}
    yield record_rounds, (0, 0, [-1, -1]), {}
    yield record_rounds, (0, 3, [-1, -1]), {}
    yield record_rounds, (5, 0, [-1, -1]), {}
    yield record_rounds, (5, 2), {"ledger": [-1, -1]}
    yield record_rounds, (3, 1.5, [-1, -1]), {}
    yield pooled_share, (4, 1), {}
    yield pooled_share, (5, 2), {}
    yield pooled_share, (0, 0), {}
    yield pooled_share, (6,), {"people": 0}
    yield stock_check, (4, 15), {}
    yield stock_check, (4, 16), {}
    yield stock_check, (4, 17), {}
    yield first_full_day, (8, 1), {}
    yield first_full_day, (8, 12), {}
    yield first_full_day, (8, 36), {}
    yield first_full_day, (8, 37), {}

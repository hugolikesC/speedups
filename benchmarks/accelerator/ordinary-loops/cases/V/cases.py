"""Check when a loop first binds a local and how long its value lasts."""


def square_tiles(n):
    total = 0
    for i in range(n):
        total += (i + 1) ** 2
    return total


def daily_orders(n, quoted_days):
    total = 0
    for i in range(n):
        if i < quoted_days:
            unit_price = 12 + 3 * i
        total += unit_price * (i + 1)
    return total


def subscription(n, rate, renewal):
    total = 0
    for i in range(n):
        if i == renewal:
            rate = rate + 2
        total += rate
    return total


def sample_hold(days, slots, delay):
    total = 0
    for day in range(days):
        for slot in range(slots):
            if slot == day + delay:
                watts = 20 + 5 * day + slot
            total += watts
    return total


def coupon_credit(n, issued, first_use, attempts):
    total = 0
    for i in range(n):
        if i == issued:
            credit = 5 + 2 * i
        if i >= first_use:
            attempts[0] += 1
            total += credit
    return total


def carton_fees(n, update_until, capacity):
    total = 0
    for i in range(n):
        if i < update_until:
            cartons = (i + capacity) // capacity
        total += 7 * cartons
    return total


def inventory_report(n, audit_day):
    total = 0
    for i in range(n):
        if i == audit_day:
            audited = 100 - 2 * i
        total += 100 - 2 * i
    return total, audited


def cases():
    yield square_tiles, (0,), {}
    yield square_tiles, (12,), {}
    yield daily_orders, (0, 0), {}
    yield daily_orders, (4, 0), {}
    yield daily_orders, (7, 2), {}
    yield daily_orders, (7,), {"quoted_days": 7}
    yield subscription, (6, 9, 0), {}
    yield subscription, (6, 9, 3), {}
    yield subscription, (6, 9), {"renewal": 6}
    yield sample_hold, (5, 3, 0), {}
    yield sample_hold, (3, 4, 1), {}
    yield sample_hold, (3, 0, 1), {}
    yield coupon_credit, (6, 2, 3, [0]), {}
    yield coupon_credit, (6, 2, 2, [0]), {}
    yield coupon_credit, (6, 2, 1), {"attempts": [4]}
    yield coupon_credit, (6, 8, 6, [0]), {}
    yield carton_fees, (9, 4, 3), {}
    yield carton_fees, (4, 1, 0), {}
    yield carton_fees, (4, 0, 0), {}
    yield carton_fees, (0, 0, 0), {}
    yield inventory_report, (6, 2), {}
    yield inventory_report, (6, 6), {}
    yield inventory_report, (0, 0), {}

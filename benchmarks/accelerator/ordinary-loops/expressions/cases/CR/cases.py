"""Compare direct totals with conditional helpers and nested generators."""


def single_items(days, initial, growth):
    return sum(initial + day * growth for day in range(days))


def packing_log(days, initial, growth, switch, capacity, logged):
    """Start shipping in packs on the switch day and record each attempt."""
    def packs(day):
        logged.append(day)
        items = initial + day * growth
        return (items + capacity - 1) // capacity

    return sum(
        packs(day) if day >= switch else initial + day * growth
        for day in range(days)
    )


def panel_areas(n, first_square, price):
    """Each sample is a single strip or a square panel of side i + 1."""
    return sum(
        price * (i + 1) ** 2 if i >= first_square else price * (i + 1)
        for i in range(n)
    )


def panel_rings(n, first_square, price):
    # Each square adds successive L-shaped borders of lengths 1, 3, 5, ...
    # The inner range reads the outer i before its own i takes over.
    return sum(
        sum(price * (2 * i + 1) for i in range(i + 1))
        if i >= first_square else price * (i + 1)
        for i in range(n)
    )


def inspection_pay(days, bonus, periods):
    """Pay once on days when any inspection falls due."""
    return sum(
        bonus if any(day % period == 0 for period in periods) else 0
        for day in range(1, days + 1)
    )


def delivery_fees(days, route_start, stops):
    """Before the new route opens, each day has a single flat charge."""
    return sum(
        5 if day < route_start else sum(fee for fee in stops[day])
        for day in range(days)
    )


def order_total(confirmed, days, forecast, initial, growth):
    """Only the active order schedule needs a valid duration."""
    return sum(
        (initial + day * growth for day in range(days))
        if confirmed else (initial for day in range(forecast))
    )


def cases():
    for days, initial, growth in ((0, 6, 1), (1, 3, 0), (8, 21, -2)):
        yield single_items, (days, initial, growth), {}
        yield packing_log, (days, initial, growth, 0, 1, []), {}

    yield packing_log, (7, 3, 2, 4, 3, [-1]), {}
    yield packing_log, (5, 3, 2, 5, 0, []), {}
    yield packing_log, (5, 3, 2, 4, 0, []), {}
    yield packing_log, (4, 0, 0, 1), {"capacity": 2, "logged": []}

    for args in ((0, 0, 5), (1, 0, 7), (9, 3, 2), (10, 10, 4), (12, 0, 3)):
        yield panel_areas, args, {}
        yield panel_rings, args, {}

    yield inspection_pay, (7, 4, []), {}
    yield inspection_pay, (16, 4, [2, 3, 6]), {}
    yield inspection_pay, (6, 5, [1, 0]), {}
    yield inspection_pay, (6, 5, [0, 1]), {}
    yield delivery_fees, (4, 4, []), {}
    yield delivery_fees, (4, 2, [None, None, [], [4, 2]]), {}
    yield delivery_fees, (3, 2, [None, None, None]), {}
    yield delivery_fees, (4, 3, []), {}
    yield order_total, (True, 8, None, 21, -2), {}
    yield order_total, (False, None, 8, 21, -2), {}
    yield order_total, (False, 8, None, 21, -2), {}

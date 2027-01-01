"""A delivery tariff depends on when daily changes take effect.

Opening and closing counts differ even for one day. Dispatch freezes the
stop count before expansion but uses the new parcel count. The invoice
also requires a named rate, even on days with no deliveries.
"""


def opening(n, routes=2, /, stops=4, parcels=5, *, rate, increase=2):
    items = 0
    for day in range(n):
        items += routes * stops * parcels
        routes += 1
        stops += increase
        parcels += 3
    return items * rate + 9


def closing(n, routes=2, /, stops=4, parcels=5, *, rate, increase=2):
    items = 0
    for day in range(n):
        routes += 1
        stops += increase
        parcels += 3
        items += routes * stops * parcels
    return items * rate + 9


def dispatch(n, routes=2, /, stops=4, parcels=5, *, rate, increase=2):
    items = 0
    for day in range(n):
        booked = routes * stops
        routes += 1
        stops += increase
        parcels += 3
        items += booked * parcels
    return items * rate + 9


def discount(n, /, routes, *, stops=10, parcels=800, credit=3):
    balance = 50
    for day in range(n):
        booked = routes * stops
        balance -= booked * parcels
        routes += 1
        stops += 2
        parcels -= 1
    return balance * credit


def cases():
    tests = []
    for fn in (opening, closing, dispatch):
        tests.append((fn, (1,), {"rate": 2}))
        tests.append((fn, (640, 7, 13), {"rate": 5, "parcels": 9, "increase": 3}))
        tests.append((fn, (385,), {"increase": 0, "rate": 1, "stops": 6}))
    tests.extend([
        (discount, (512,), {"routes": 8}),
        (discount, (13, 4), {"credit": -2, "parcels": 21}),
        (opening, (0,), {"rate": 4, "increase": None}),
        (closing, (2,), {"rate": 4, "increase": None}),
        (dispatch, (5, 3), {"rate": 0.5}),
        (opening, (0,), {}),
        (opening, (640, 2, 4, 5, 7, 3), {}),
        (opening, (640, 2, 4), {"stops": 8, "rate": 2}),
        (opening, (640,), {"routes": 4, "rate": 2}),
        (opening, (640,), {"rate": 2, "bonus": 5}),
        (discount, (512,), {}),
        (discount, (512, 1, 7), {}),
        (discount, (512, 1), {"routes": 5}),
    ])
    return tuple(tests)

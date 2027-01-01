"""Electricity charges where short tables can drive long loops.

Small dimensions can multiply, a large fixed fee adds no visits, and a
missing price can first matter on the final reading of a billing period.
"""


def daily(days, charges, fixed_fee=0):
    cents = 0
    for day in range(days):
        cents += charges[day % len(charges)]
    return cents + fixed_fee


def interval_bill(days, slots, load, rates):
    cents = 0
    for day in range(days):
        for slot in range(slots):
            cents += load[slot % len(load)] * rates[day % len(rates)]
    return cents


def contract(readings, block_size, load, prices):
    cents = 0
    for i in range(readings):
        cents += load[i % len(load)] * prices[i // block_size]
    return cents


def weekly(weeks, change_week, old, new):
    cents = 0
    for week in range(weeks):
        rates = old if week < change_week else new
        for day in range(7):
            cents += rates[day]
    return cents


def switching_cost(steps, successor, level, start, fee):
    cents = 0
    state = start
    for step in range(steps):
        destination = successor[state]
        if level[destination] != level[state]:
            cents += fee
        state = destination
    return cents


def cases():
    load = (4, 2, 3, 6)
    rates = (9, 11, 12)
    old = (16, 16, 16, 16, 16, 10, 10)
    new = (18, 18, 18, 18, 18, 11, 11)
    return [
        (daily, (0, []), {"fixed_fee": 10**9}),
        (daily, (383, list(old)), {}),
        (daily, (384, old), {}),
        (daily, (), {"charges": list(old), "days": 385}),
        (daily, (True, [19]), {"fixed_fee": 10**8}),
        (interval_bill, (19, 20, load, rates), {}),
        (interval_bill, (16, 24, load, rates), {}),
        (interval_bill, (11, 35, load, rates), {}),
        (interval_bill, (80, 96, load, rates), {}),
        # The fourth tariff is first read at index 3 * block_size.
        (contract, (382, 127, load, rates), {}),
        (contract, (384, 128, load, rates), {}),
        (contract, (385, 128, load, list(rates)), {}),
        (contract, (385, 128, load, rates + (13,)), {}),
        (contract, (2049, 512, load), {"prices": [9, 11, 12, 13]}),
        # The first Sunday on the new price list is the 385th day.
        (weekly, (54, 54, old, new[:-1]), {}),
        (weekly, (55, 54, old, new[:-1]), {}),
        (weekly, (55, 54, old, new), {}),
        (switching_cost, (386, [1, 2, 0], [0, 0, 1], 0, 3), {}),
        (switching_cost, (1, [1, 0], [2, 3], -1), {"fee": 10**9}),
        (switching_cost, (4000, [1, 2, 3, 1], [0, 1, 1, 2], 0, 5), {}),
    ]

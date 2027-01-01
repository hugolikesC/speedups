"""Daily allocations with changing limits, irregular tables and reused state.

A period can skip a bad entry or run past the last entry. Reassigning a
parameter inside the loop can change later visits. Writing unfilled orders
back to the request list changes the next cycle and can precede an error.
"""


def scheduled(n, requests, start, period, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % period
        total += min(requests[index], cap)
    return total


def four_days(n, requests, start, old, new):
    pivot = n // 5
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 4
        total += min(requests[index], cap)
    return total


def advancing_start(n, requests, start, old, new):
    pivot = n // 5
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        start = (start + day) % 4
        total += min(requests[start], cap)
    return total


def overwritten_limit(n, requests, start, old, new):
    pivot = n // 5
    total = 0
    for day in range(n):
        new = old if day < pivot else new
        index = (start + day) % 4
        total += min(requests[index], new)
    return total


def shrinking_period(n, requests, start, period, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        period = (start + day) % period
        total += min(requests[period], cap)
    return total


def record_unfilled(n, requests, unfilled, start, old, new):
    pivot = n // 5
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 4
        accepted = min(requests[index], cap)
        total += accepted
        unfilled[index] = requests[index] - accepted
    return total


def cases():
    orders = [11, 23, 8, 17]
    shared = orders[:]
    partial = [11, 23, None, 17]
    return [
        (scheduled, (813, [6, 11, 20, 8, 16], 4, 5, 7, 17), {}),
        (scheduled, (601, [6, 11, 20, 8, "closed"], 2, 4, 7, 17), {}),
        (scheduled, (601, [6, 11, 20, 8, "closed"], 2, 5, 7, 17), {}),
        (scheduled, (3, [3, 7, 12], 0, 4, 2, 8), {}),
        (scheduled, (4, [3, 7, 12], 0, 4, 2, 8), {}),
        (scheduled, (800, [[7], [5]], 0, 2, 5, 9), {}),
        (scheduled, (810, {0: 3, 1: 6, 2: 10}, 1, 3, 4, 7), {}),
        (scheduled, (810, {0: 3, 2: 10}, 2, 3, 4, 7), {}),
        (scheduled, (0, None, 0, 5, 4, 8), {}),
        (four_days, (613, orders[:], 1, 9, 18), {}),
        (four_days, (613, [11, 23, 8.5, 17], 1, 9, 18), {}),
        (four_days, (613, orders[:], 1, 9), {"new": [18]}),
        (advancing_start, (613, orders[:], 1, 9, 18), {}),
        (overwritten_limit, (613, orders[:], 1, 9, 18), {}),
        (overwritten_limit, (4, orders[:], 1, 9, 18), {}),
        (shrinking_period, (3, orders[:], 3, 4, 9, 18), {}),
        (shrinking_period, (613, orders[:], 3, 4, 9, 18), {}),
        (record_unfilled, (613, orders[:], orders[:], 1, 9, 18), {}),
        (record_unfilled, (613, shared, shared, 1, 9, 18), {}),
        (record_unfilled, (613, partial, partial, 0, 9, 18), {}),
    ]

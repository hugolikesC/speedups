"""Daily print orders with a capacity change and similar scheduling rules."""


def accepted(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % m
        total += min(requests[index], cap)
    return total


def weekly(n, requests, old, new, start=0):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 7
        total += min(requests[index], cap)
    return total


def inclusive(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day <= pivot else new
        index = (start + day) % m
        total += min(requests[index], cap)
    return total


def backwards(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start - day) % m
        total += min(requests[index], cap)
    return total


def unwrapped(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = start + day % m
        total += min(requests[index], cap)
    return total


def minimum_charge(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % m
        total += max(requests[index], cap)
    return total


def delayed(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    index = start
    for day in range(n):
        cap = old if day < pivot else new
        total += min(requests[index], cap)
        index = (start + day) % m
    return total


def backlog(n, requests, start, old, new, m, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % m
        filled = min(requests[index], cap)
        requests[index] -= filled
        total += filled
    return total


def cases():
    cycle = [7, 2, 1, 16, 3]
    week = [10, 1, 2, 13, 4, 9, 0]
    plan = (398, cycle, 1, 4, 9, 5, 3)
    return (
        (accepted, plan, {}),
        (accepted, (701, cycle, -8, 12, 2, 5), {"divisor": 1}),
        (accepted, (385, [8], 3, 6, 1, 1, 400), {}),
        (accepted, (0, [], 0, 1, 2, 0, 2), {}),
        (accepted, (0, [], 0, 1, 2, 0, 0), {}),
        (accepted, (399, [], 0, 1, 2, 0, 2), {}),
        (accepted, (397, [1.75, 4, 8], 0, 6, 3, 3, 2), {}),
        (weekly, (384, week, 6, 11), {}),
        (weekly, (385, week, 6, 11), {"start": -3}),
        (weekly, (3, [12, 7, 4], 4, 9), {}),
        (weekly, (385, [12, 7, 4], 4, 9), {}),
        (inclusive, plan, {}), (backwards, plan, {}),
        (unwrapped, plan, {}),
        (minimum_charge, plan, {}), (delayed, plan, {}),
        (backlog, (398, cycle.copy(), 1, 4, 9, 5, 3), {}),
        (backlog, (398, [10, "late", 3], 0, 4, 9, 3, 3), {}),
        (accepted, (387, cycle, 2, 5, None, 5, 1), {}),
    )

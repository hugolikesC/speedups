"""Check five-day demand spikes, signed caps and changing pivot bindings."""


def served(n, requests, start, old, new, divisor):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def shifted(n, requests, start, old, new, offset):
    pivot = n // 2 + offset
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def inclusive(n, requests, start, old, new):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = old if day <= pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def reversed_test(n, requests, start, old, new):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = new if pivot <= day else old
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def one_day(n, requests, start, normal, special):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = special if day == pivot else normal
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def reused(n, requests, start, old, new):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        pivot = (start + day) % 5
        total += min(requests[pivot], cap)
    return total


def shadowed(n, requests, start, pivot, new):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = pivot if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def billed(n, requests, start, old, new, ceiling, cost):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap, ceiling)
    return total * cost


def cases():
    spike = (503, [0, 0, 0, 0, 11], 3, 4, 11)
    signed = (610, [-9, 3, 14, 8, -2], -6, -3, 5)
    return (
        (served, spike + (2,), {}),
        (inclusive, spike, {}),
        (reversed_test, spike, {}),
        (one_day, spike, {}),
        (served, signed + (3,), {}),
        (served, signed + (1,), {}),
        (served, signed + (-2,), {}),
        (served, signed + (0.5,), {}),
        (served, (0, [], 0, 1, 2, "3"), {}),
        (shifted, spike, {"offset": -252}),
        (shifted, spike, {"offset": 253}),
        (shifted, (1, [0, 0, 0, 0, 11], 4, 4, 11, 0), {}),
        (reused, spike, {}),
        (reused, (6, [9, 8, 7, 6, 5], 1, 1, 9), {}),
        (billed, spike + (8, 1), {}),
        (billed, signed + (0, -17), {}),
        (billed, signed + (-8, 2), {}),
        (billed, spike + (None, 1), {}),
        (one_day, (9, [1, 2, 3, 4, 5], 0, 7, None), {}),
        (reversed_test, (1, [3, 2, 2, 9, 0], 1, None, 4), {}),
        (shadowed, spike, {}),
    )

"""Daily booking caps with mixed argument binding and exceptional inputs.

The roster split is evaluated even on empty plans. Table access and the
choice of capacity happen only on visited days. A fee or a sampling stride
changes the calculation even when the rest of the loop looks identical.
"""


def bookings(n, requests, old, new, start=0, period=4, divisor=2):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % period
        total += min(requests[index], cap)
    return total


def reserved(n, requests, /, start=0, *, old, new=6):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 4
        total += min(requests[index], cap)
    return total


def invoices(n, requests, old, new, start, fee):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 4
        total += min(requests[index], cap) * fee
    return total


def sampled(n, requests, old, new, start, stride):
    pivot = n // 2
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day * stride) % 4
        total += min(requests[index], cap)
    return total


def cases():
    demand = [2, 9, 4, 13]
    return (
        (bookings, (509, demand, 3, 7), {}),
        (bookings, (911, demand), {"new": 11, "old": 5, "start": -3, "divisor": 3}),
        (reserved, (600, demand), {"old": 7}),
        (reserved, (601, demand, 3), {"new": 10, "old": 1}),
        (reserved, (), {"n": 510, "requests": demand, "old": 3}),
        (reserved, (510, demand), {"new": 4}),
        (reserved, (510, demand, 2, 3), {"old": 5}),
        (bookings, (500, demand, 4, 2), {"old": 9}),
        (bookings, (0, [], None, None), {"period": 0}),
        (bookings, (0, [], 1, 2), {"divisor": 0}),
        (bookings, (501, demand, 3, 4), {"period": 0}),
        (bookings, (501, demand, None, 5), {"divisor": 502}),
        (bookings, (902, demand, 4, None), {}),
        (bookings, (512, [2.0, 9, 4, 13], 2, 2), {}),
        (bookings, (512.0, demand, 2, 3), {}),
        (bookings, (2, [2, 9], 2, 7), {}),
        (bookings, (503, [2, 9], 2, 7), {}),
        (bookings, (509, {0: 2, 1: 9}, 2, 7), {}),
        (invoices, (811, demand, 4, 8, 1, 2**62 + 5), {}),
        (invoices, (511, demand, 4, 8, -1, 0.1), {}),
        (sampled, (803, demand, 6, 8, 1, 10**15 - 2), {}),
        (sampled, (501, demand, 6, 8, 0, -10**15), {}),
    )

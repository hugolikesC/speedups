"""Daily allocations at schedule wraparound and the capacity change.

An empty schedule can skip the remainder operation but still divides to
set the change date. A reversed calendar or an inclusive last day changes
which requests face each limit. When a request equals the capacity,
min keeps the type of the request.
"""


def allocated(n, requests, start, period, divisor, old, new):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % period
        total += min(requests[index], cap)
    return total


def weekly(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 7
        total += min(requests[index], cap)
    return total


def through_change(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day <= pivot else new
        index = (start + day) % 7
        total += min(requests[index], cap)
    return total


def reverse_week(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start - day) % 7
        total += min(requests[index], cap)
    return total


def cases():
    wide = [99] + [4] * 62 + [-9]
    week = [2, 44, 5, 39, 8, 22, 51]
    return [
        (allocated, (0, [], 0, 0, 3, 4, 8), {}),
        (allocated, (0, [6], 0, 1, 0, 4, 8), {}),
        (allocated, (1, [11], -1, 1, 3, 2, 7), {}),
        (allocated, (385, [8], -103, 1, 1, -3, 6), {}),
        (allocated, (384, [-5, 8], -3, 2, 2, 6, -2), {}),
        (allocated, (385, [-5, 8], -3, 2, 2, 6, -2), {}),
        (allocated, (520, [2, 5, 9], 4, 3, 521, None, 6), {}),
        (allocated, (517, [2, 5, 9], 4, 3, 1, 6, None), {}),
        # End just before, on and just after eight complete rotations.
        (allocated, (511, wide[:], 1, 64, 2, 8, 71), {}),
        (allocated, (512, wide[:], 0, 64, 2, 8, 71), {}),
        (allocated, (513, wide[:], -10**12 - 1, 64, 2, 8, 71), {}),
        # A negative period can reach the surplus entry by negative indexing.
        (allocated, (505, [1, 3, 5, 19], 8, 3, 2, 7, 17), {}),
        (allocated, (505, [1, 3, 5, 19], 8, -3, 2, 7, 17), {}),
        (allocated, (513, [-3, 6, 11], -19, 3, -2, 2, 9), {}),
        (allocated, (500, [2, 5, 7], 0, 4, 3, 2, 6), {}),
        (allocated, (500, [2], 0, 0, 3, 2, 6), {}),
        (allocated, (500, [4, 8], 1.0, 2, 3, 4, 9), {}),
        (weekly, (500, week[:], 1, 12, 47), {}),
        (through_change, (500, week[:], 1, 12, 47), {}),
        (reverse_week, (500, week[:], 1, 12, 47), {}),
        (weekly, (500, [4.0] * 7, -7, 4, 4), {}),
        (weekly, (500, [4] * 7, -7), {"old": 4.0, "new": 4.0}),
    ]

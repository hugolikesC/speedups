"""Count hourly bookings accepted as a studio changes room capacity.

A demand spike moves across the changeover one hour at a time. Reversing
the comparison and its branches preserves the cutoff, while including
the cutoff in the old shift can change the answer. On equal requests
and limits, min keeps the type of its first argument.
"""


def schedule(n, requests, start, old, new):
    pivot = n // 2
    accepted = 0
    for hour in range(n):
        cap = old if hour < pivot else new
        index = (start + hour) % 5
        accepted += min(requests[index], cap)
    return accepted


def inclusive(n, requests, start, old, new):
    pivot = n // 2
    accepted = 0
    for hour in range(n):
        cap = old if hour <= pivot else new
        index = (start + hour) % 5
        accepted += min(requests[index], cap)
    return accepted


def variable(n, requests, start, old, new, period, divisor):
    pivot = n // divisor
    accepted = 0
    for hour in range(n):
        cap = old if hour < pivot else new
        index = (start + hour) % period
        accepted += min(requests[index], cap)
    return accepted


def flexible(n, requests, start, old, new, period, divisor):
    pivot = n // divisor
    accepted = 0
    for hour in range(n):
        cap = old if pivot > hour else new
        index = (start + hour) % period
        accepted += min(requests[index], cap)
    return accepted


def cap_first(n, requests, start, old, new, period, divisor):
    pivot = n // divisor
    accepted = 0
    for hour in range(n):
        cap = new if hour >= pivot else old
        index = (hour + start) % period
        accepted += min(cap, requests[index])
    return accepted


def delayed(n, requests, start, old, new):
    pivot = n // 2
    accepted = 0
    for hour in range(n):
        cap = new if pivot <= hour else old
        index = (hour - start) % 5
        accepted += min(requests[index], cap)
    return accepted


def backwards(n, requests, start, old, new):
    pivot = n // 2
    accepted = 0
    for hour in range(n):
        cap = old if hour < pivot else new
        index = (start - hour) % 5
        accepted += min(requests[index], cap)
    return accepted


def cases():
    # Hour 201 starts the new shift. The peak falls at 200, 201 or 202.
    for offset in (-1, -2, -3):
        for fn in (schedule, inclusive):
            yield fn, (403, [0, 0, 0, 0, 17], offset, 2, 9), {}
    for fn in (schedule, delayed, backwards):
        yield fn, (417, [1, 8, 4, 17, 2], 1, 14, 3), {}
    for fn in (flexible, cap_first):
        yield fn, (521, [1, 8, 4, 17], -9, 14, 3, 4, 3), {}
        yield fn, (401, [6], -5, 6.0, 6.0, 1, 2), {}
    yield schedule, (1, [7, 6, 8, 3, 5], 0, None, 4), {}
    yield schedule, (387, [7, 6, 8, 3], 2, 9, 6), {}
    yield flexible, (0, [], 1, 5, 8, 0, 2), {}
    yield flexible, (0, [3], 1, 5, 8, 1, 0), {}
    yield cap_first, (400, [3], 0, 9, 5, 0, 2), {}
    yield cap_first, (605, (8, 5, 9), 4, 3, None, 3), {"divisor": 1}
    yield flexible, (5, [9, 6, 1, 3], -2, 7, 2, 4, 9), {}
    yield inclusive, (1, [6, 2, 3, 4, 1], 0, 2, 8), {}
    yield variable, (521, [1, 8, 4, 17], -9, 14, 3, 4, 3), {}

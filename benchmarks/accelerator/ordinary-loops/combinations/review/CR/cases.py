"""Test daily parcel dispatch against a repeating workload.

Calendar days, positions in the demand table and days since the roster
change can differ. Using the wrong one may alter totals or hide an
invalid lookup, even if the same five entries recur in both rosters.
"""


def dispatch(n, requests, start, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def by_period(n, requests, start, period, old, new):
    pivot = n // period
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % period
        total += min(requests[index], cap)
    return total


def weekly_limit(n, requests, start, old, new):
    pivot = n // 100
    total = 0
    for day in range(n):
        cap = old if day % 5 < pivot else new
        index = (start + day) % 5
        total += min(requests[index], cap)
    return total


def restart(n, requests, start, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        elapsed = day if day < pivot else day - pivot
        index = (start + elapsed) % 5
        total += min(requests[index], cap)
    return total


def paired_days(n, requests, start, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        pair = day // 2
        position = start + pair
        index = position % 5
        total += min(requests[index], cap)
    return total


def previous_day(n, requests, start, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[index - 1], cap)
    return total


def unwrapped(n, requests, start, old, new):
    pivot = n // 4
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 5
        total += min(requests[day], cap)
    return total


def cases():
    return (
        (dispatch, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (dispatch, (396, [1, 14, 5, 20, 0], -16, 2, 9), {}),
        (dispatch, (400, [0, 18, 1, 6, 9], 101), {"old": 12, "new": 3}),
        (dispatch, (5, [4, 2, 7, 0, 6], 1.5, 3, 5), {}),
        (by_period, (421, [5, 1, 9, 13, 4, 0], 11, 6, 4, 8), {}),
        (by_period, (421, [5, 1, 9, 13, 4, 0], 11, 4, 4, 8), {}),
        (by_period, (421, [5, 1, 9, 13, 4, 0], 11, 7, 4, 8), {}),
        (by_period, (0, [], 9, 1, 2, 6), {}),
        (weekly_limit, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (weekly_limit, (396, [1, 14, 5, 20, 0], 0, 2, 9), {}),
        (restart, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (restart, (9, [2, 8, 0, 4, 3], -1, 6, 1), {}),
        (paired_days, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (paired_days, (7, [7, 2, 3, 9, 8], 3, 5, 1), {}),
        (previous_day, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (previous_day, (1, [1, 0, 0, 0, 7], 0, 2, 9), {}),
        (unwrapped, (396, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (unwrapped, (3, [1, 14, 5, 20, 0], 4, 2, 9), {}),
        (by_period, (421, [5, 1, 9, 13, 4, 0], 11, -4, 4, 8), {}),
        (by_period, (421, [5, 1, 9, 13, None], 11, 4, 4, 8), {}),
    )

"""Daily appointment limits with periodic demand or changing state.

Reusing an input or the cutoff as a local can change later days.
Depleting a queue also leaves visible writes, even before an error.
"""


def served(n, requests, start, period, divisor, old, new):
    pivot = n // divisor
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % period
        total += min(requests[index], cap)
    return total


def rotation(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 3
        total += min(requests[index], cap)
    return total


def overwritten_limit(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        new = old if day < pivot else new
        index = (start + day) % 3
        total += min(requests[index], new)
    return total


def rolling_start(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        start = (start + day) % 3
        total += min(requests[start], cap)
    return total


def moved_cutoff(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        pivot = (start + day) % 3
        total += min(requests[pivot], cap)
    return total


def deplete(n, requests, start, old, new):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 3
        taken = min(requests[index], cap)
        total += taken
        requests[index] -= taken
    return total


def shadow_min(n, requests, start, old, new, min):
    pivot = n // 3
    total = 0
    for day in range(n):
        cap = old if day < pivot else new
        index = (start + day) % 3
        total += min(requests[index], cap)
    return total


def cases():
    return (
        (served, (521, [3, 8, 1, 9], 3, 4, 2, 4, 7), {}),
        (served, (509, [9], -2, 1, 600), {"old": 2, "new": 8}),
        (served, (0, [], 0, 0, 2, 5, 8), {}),
        (served, (0, [5], 0, 1, 0, 2, 9), {}),
        (served, (403, [5, 9], 1, 2, 3, 2.5, 7), {}),
        (rotation, (503, [7, 15, 2], 0, 3, 10), {}),
        (rotation, (1, [7, 15, 2], 1, None, 10), {}),
        (overwritten_limit, (503, [7, 15, 2], 0, 3, 10), {}),
        (overwritten_limit, (2, [7, 15, 2], 0, 3, 10), {}),
        (rolling_start, (503, [7, 15, 2], 0, 3, 10), {}),
        (moved_cutoff, (503, [7, 15, 2], 0, 3, 10), {}),
        (deplete, (503, [7, 15, 2], 0, 3, 10), {}),
        (deplete, (5, [7, 15, 2], 1), {"old": 2, "new": 3}),
        (deplete, (500, [7, 15], 0, 3, 10), {}),
        (deplete, (500, (7, 15, 2), 0, 3, 10), {}),
        (deplete, (0, [], 1, 3, 10), {}),
        (shadow_min, (503, [7, 15, 2], 0, 3, 10, 1), {}),
        (shadow_min, (0, [], 0, 3, 10, None), {}),
        (deplete, (398, [200, 500, 990], 0, 4, None), {}),
        (served, (501, [6], 0, 0, 2, 5, 8), {}),
    )

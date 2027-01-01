"""Price assignments at branch boundaries.

A missed assignment on the first pass leaves an unbound local. Later misses
can silently reuse an earlier price. Reassigning a parameter on both paths
can also hide a dependence on the previous iteration.
"""


def peak(n, center, radius, base):
    total = 0
    for i in range(n):
        offset = i - center
        if offset ** 2 <= radius ** 2:
            price = base + 2 * i
        else:
            price = base - i
        total += (i + 1) * price
    return total


def deductions(n, cut, early, late):
    total = 9
    for i in range(n):
        if i < cut:
            price = early + i
        else:
            price = late - i
        total -= price
    return total


def skipped(n, skip):
    total = 0
    for i in range(n):
        if i != skip:
            price = 3 + 4 * i
        total += price
    return total


def different_names(n, cut):
    total = 0
    for i in range(n):
        if i < cut:
            price = 15 + i
        else:
            prices = 15 - i  # Deliberately assigned to a different local.
        total += price
    return total


def carried(n, reset, price):
    total = 0
    for i in range(n):
        if i == reset:
            price = 7
        else:
            price = price + 3
        total += price
    return total


def recorded(n, cut, missing):
    total = 0
    for i in range(n):
        if i < cut:
            price = i + 1
        else:
            missing.append(i)
        total += price
    return total


def cases():
    jobs = []
    for n, cut in ((0, 0), (1, 0), (3, 1), (7, -1), (9, 9), (391, 390), (423, 128)):
        jobs.append((peak, (n, cut, 3, 15), {}))
        jobs.append((deductions, (n, cut, 41, -5), {}))
        jobs.append((skipped, (n, cut), {}))
        jobs.append((different_names, (n, cut), {}))
        jobs.append((carried, (n, cut), {"price": -4}))
    for cut in (0, 3, 7, 8):
        jobs.append((recorded, (8, cut), {"missing": []}))
    jobs.extend([
        (peak, (403, 14, 0, 0.5), {}),
        (peak, (410, 177, 0, 13), {}),
        (deductions, (405, 405, 6, None), {}),
        (deductions, (405, 404, 6, None), {}),
        (deductions, (399, 0, "unused", 7), {}),
        (carried, (12, 0, None), {}),
        (carried, (12, 1, None), {}),
        (carried, (6, 2, True), {}),
        (skipped, (400, 0), {}),
    ])
    return jobs

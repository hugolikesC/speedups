"""A saved value must survive later assignments to the original name.

The final subtraction applies to the entire expression. Other probes cover
a carried price, a parallel update, degree thirteen and a discarded division
that can still raise an exception when the loop is entered.
"""


def revision(first, stop, origin, shift):
    balance = 19
    for tick in range(first, stop):
        delta = tick - origin
        previous = delta
        delta = delta + shift
        previous = (previous ** 3) ** 2
        delta = (delta ** 3) ** 2
        balance -= delta - previous
    return balance


def grid(rows, start, stop, offset):
    balance = -11
    for row in range(rows):
        for column in range(start, stop):
            gap = column - row
            saved = gap
            gap = gap ** 3
            cube = gap
            gap = gap ** 2
            saved = saved - offset
            balance -= saved * cube - gap ** 2
    return balance


def descending(first, stop, stride, origin):
    balance = 8
    for tick in range(first, stop, stride):
        change = tick - origin
        signed = change
        change = change ** 2
        change = change ** 2
        signed = signed * change
        balance -= -signed
    return balance


def carried(n, price):
    balance = 3
    for day in range(n):
        old = price
        price = price + day
        balance -= price ** 2 - old ** 2
    return balance


def parallel(n, adjustment):
    balance = 5
    for day in range(n):
        base = day + adjustment
        revised = base * 2
        base, revised = revised, revised - base
        balance -= base - revised ** 2
    return balance


def beyond(first, stop):
    balance = 2
    for tick in range(first, stop):
        power = tick
        factor = power
        power = (power ** 3) ** 2
        power = power ** 2
        balance -= factor * power
    return balance


def replaced(n, divisor):
    balance = -1
    for day in range(n):
        part = day // divisor
        part = day - 2
        balance -= part ** 2
    return balance


def cases():
    high = 10**15
    return [
        (revision, (high - 384, high, high - 192, 1), {}),
        (revision, (high - 385, high, high - 192), {"shift": 1}),
        (revision, (-high, -high + 501, -high + 100, -2), {}),
        (revision, (1, 509, -high, 0), {}),
        (revision, (1, 2, 0, -1), {}),
        (grid, (16, -12, 12, 3), {}),
        (grid, (35, high - 11, high, -6), {}),
        (grid, (501, 4, 4, 9), {}),
        (descending, (600, -601, -2, 0), {}),
        (descending, (high, high - 1200, -3, high - 3), {}),
        (descending, (3, 3, 0, 1), {}),
        (carried, (407, -32), {}),
        (carried, (3, 9), {}),
        (parallel, (389, -2), {}),
        (parallel, (1, 4), {}),
        (beyond, (-205, 206), {}),
        (beyond, (-205, 205), {}),
        (replaced, (0, 0), {}),
        (replaced, (480, 0), {}),
        (replaced, (480, 3), {}),
    ]

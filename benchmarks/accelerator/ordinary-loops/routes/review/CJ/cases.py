"""A price test reads the local value in force at that point in the loop.

Rebinding the name after testing it must preserve the old comparison. Nested
choices remain lazy, and a carried rate must be assigned before its first use.
The small and long calls check the same rules on either side of the shortcut.
"""


def separate(n, cut):
    total = 11
    for i in range(n):
        offset = i - cut
        price = 50 - offset if offset < 0 else 100 + offset
        total += price * (i + 1)
    return total


def rebound(n, cut):
    total = 11
    for i in range(n):
        price = i - cut
        price = 50 - price if price < 0 else 100 + price
        total += price * (i + 1)
    return total


def nearby(n, center, scale):
    total = 7
    for i in range(n):
        distance = i - center
        square = scale * distance**2
        if square < scale + 1:
            price = 70 - distance
        else:
            price = 30 + distance
        total -= price * (distance + 2)**2
    return total


def nested(n, cut, special):
    total = 11
    for i in range(n):
        offset = i - cut
        price = 50 - offset if offset < 0 else (special if offset == 0 else 100 + offset)
        total += price * (i + 1)
    return total


def two_tests(n, cut, ceiling):
    total = 0
    for i in range(n):
        rate = 3 if i < cut else 2
        charge = rate * i
        total += charge if charge < ceiling else ceiling
    return total


def carry(n, reset):
    total = 0
    for i in range(n):
        price = 25 if i == reset else price + 1
        total += price
    return total


def revised(n, cut):
    total = 0
    for i in range(n):
        price = i + 5
        original = price
        price = price - 3
        if price <= cut:
            total += original
        else:
            total += price
    return total


def cases():
    return (
        (separate, (701, 339), {}),
        (rebound, (701, 339), {}),
        (separate, (4, 1), {}),
        (rebound, (4, 1), {}),
        (nearby, (1001, 500, 999999999999999), {}),
        (nearby, (500, 499), {"scale": 1}),
        (nested, (701, 339, 100), {}),
        (nested, (701, 339, -1), {}),
        (nested, (600, 600, None), {}),
        (nested, (600, 599, None), {}),
        (two_tests, (800, 300, 750), {}),
        (carry, (0, 1), {}),
        (carry, (588, 0), {}),
        (carry, (588, 1), {}),
        (revised, (900, 450), {}),
        (revised, (5, 2), {}),
    )

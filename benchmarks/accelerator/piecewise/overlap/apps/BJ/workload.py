"""Newspaper printing bill in cents for an order sorted by delivery route.

One district gets an extra section. The printer quotes a lower price per
folded sheet after an agreed number of copies, including any extra sheets.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(1, n // 2)
    last = rng.randint(first + 1, n - 2)
    regular = rng.randint(4, 10)
    expanded = regular + rng.randint(1, 3)
    threshold = rng.randint(1, n - 1)
    bulk = rng.randint(1, 3)
    initial = bulk + rng.randint(1, 2)

    # (x - first)(x - last) includes both ends of the district.
    sheets = ("if", "<=", 1, -first - last, first * last, expanded, regular)
    cents = ("if", "<", 0, 1, -threshold, initial, bulk)
    return n, ("*", sheets, cents)


def direct(n, expr):
    _, sheets, cents = expr
    _, _, _, b, c, expanded, regular = sheets
    _, _, _, _, offset, initial, bulk = cents
    # Recover the delivery block once, then bill each copy separately.
    span = isqrt(b * b - 4 * c)
    first = (-b - span) // 2
    last = first + span
    threshold = -offset
    total = 0
    for copy in range(n):
        count = expanded if first <= copy <= last else regular
        price = initial if copy < threshold else bulk
        total += count * price
    return total

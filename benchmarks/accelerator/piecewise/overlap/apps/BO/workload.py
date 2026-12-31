"""Wrapping cost in cents for a holiday gift box packing list.

Corporate orders contain more boxes. A separate run uses foil ribbon
on every box and may overlap the corporate orders.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Leave at least one regular order on each side of the corporate run.
    batch = rng.randint(n // 4 + 1, n // 2)
    first = rng.randint(1, n - batch - 1)
    last = first + batch - 1
    boxes = ("if", ">=", -1, first + last, -first * last,
             rng.randrange(6, 25, 2), rng.randint(1, 3))

    # The foil run lies strictly between two ordinary wrapping orders.
    length = rng.randint(1, n // 4)
    before = rng.randint(0, n - length - 2)
    after = before + length + 1
    plain = rng.randint(20, 50)
    cents = ("if", ">", -1, before + after, -before * after,
             plain + rng.randint(8, 35), plain)
    return n, ("*", boxes, cents)


def _ends(rule):
    # The two boundary indices have sum b and product -c.
    b, c = rule[3], rule[4]
    gap = isqrt(b * b + 4 * c)
    return (b - gap) // 2, (b + gap) // 2


def direct(n, expr):
    _, boxes, cents = expr
    first, last = _ends(boxes)
    before, after = _ends(cents)
    bulk, regular = boxes[5:]
    foil, plain = cents[5:]
    total = 0
    for order in range(n):
        quantity = bulk if first <= order <= last else regular
        rate = foil if before < order < after else plain
        total += quantity * rate
    return total

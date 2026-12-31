"""Catering bill in cents for rowing crews in regatta pickup order.

Coxed eights collect meals together between blocks of coxless fours.
A separate lunch service replaces packed meals with hot plates.
"""


def generate(seed, n):
    from random import Random

    draw = Random(seed)
    first = draw.randint(1, n // 4)
    last = draw.randint(n // 2, 3 * n // 4 - 1)
    # Each boat class can also book one meal for a coach.
    eight = 9 + draw.randint(0, 1)
    four = 4 + draw.randint(0, 1)
    portions = ("if", "<=", 1, -first - last, first * last, eight, four)

    # These two tickets receive the last packed meal before lunch and
    # the first packed meal after it. Only intervening tickets get plates.
    before = draw.randint(n // 4, n // 2 - 1)
    after = draw.randint(3 * n // 4 + 1, n - 1)
    packed = 25 * draw.randint(20, 28)
    plate = packed + 25 * draw.randint(6, 14)
    price = ("if", "<", 1, -before - after, before * after, plate, packed)
    return n, ("*", portions, price)


def _tickets(choice):
    from math import isqrt

    _, _, _, b, c, inside, outside = choice
    gap = isqrt(b * b - 4 * c)
    return (-b - gap) // 2, (-b + gap) // 2, inside, outside


def direct(n, expr):
    first, last, eight, four = _tickets(expr[1])
    before, after, plate, packed = _tickets(expr[2])
    cents = 0
    for ticket in range(n):
        meals = eight if first <= ticket <= last else four
        cents += meals * (plate if before < ticket < after else packed)
    return cents

"""Bill a workshop in cents for drills rented by the minute.

An extra crew borrows drills during assembly. A supplier discount starts
midway through assembly and continues after the crew returns its drills.
"""

from math import isqrt
import random


def generate(seed, n):
    rng = random.Random(seed)
    pickup = rng.randint(1, n // 4)
    sale = rng.randint(n // 4 + 1, n // 2)
    returned = rng.randint(n // 2 + 1, 3 * n // 4)
    expiry = rng.randint(3 * n // 4 + 1, n - 1)
    drills = rng.randint(1, 4)
    extra = rng.randint(1, 5)
    cents = rng.randint(5, 14)
    discount = rng.randint(1, 3)

    # Both roots are billed minutes. The return and expiry minutes are out.
    last = returned - 1
    quantity = ("if", "<=", 1, -pickup - last, pickup * last, drills + extra, drills)
    last = expiry - 1
    price = ("if", "<=", 1, -sale - last, sale * last, cents - discount, cents)
    return n, ("*", quantity, price)


def _window(rule):
    # The discriminant is the squared distance between the two endpoints.
    _, _, _, b, c, active, ordinary = rule
    span = isqrt(b * b - 4 * c)
    return (-b - span) // 2, (-b + span) // 2, active, ordinary


def direct(n, expr):
    first, last, peak, usual = _window(expr[1])
    start, end, reduced, standard = _window(expr[2])
    total = 0
    for minute in range(n):
        count = peak if first <= minute <= last else usual
        price = reduced if start <= minute <= end else standard
        total += count * price
    return total

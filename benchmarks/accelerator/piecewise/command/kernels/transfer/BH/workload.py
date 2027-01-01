"""Net binding invoice in cents for a numbered run of hardcovers.

Foil stamping, ribbon markers and publisher-supplied endpapers each
cover a separate range of copy numbers. Those ranges may overlap.
"""

from math import isqrt
from random import Random


def _lot(rng, n, cents):
    first = rng.randrange(1, n - 2)
    last = rng.randrange(first + 1, n - 1)
    # (x - first)(x - last) includes both endpoints when nonpositive.
    return ("if", "<=", 1, -first - last, first * last, cents, 0)


def generate(seed, n):
    rng = Random(seed)
    base = rng.randrange(450, 851, 5)
    # Staff inspect the first few copies by hand before releasing the run.
    checks = ("if", "<", 0, 1, -rng.randint(1, 3), rng.randint(90, 180), 0)
    foil = _lot(rng, n, rng.randint(45, 95))
    ribbon = _lot(rng, n, rng.randint(15, 40))
    paper_credit = _lot(rng, n, rng.randint(35, 80))

    # Only additional copies after the agreed quantity earn the discount.
    quantity = rng.randint(n // 2, 3 * n // 4)
    discount = ("if", ">=", 0, 1, -quantity, rng.randint(12, 32), 0)
    charges = ("+", ("+", base, checks), ("+", foil, ribbon))
    credits = ("+", paper_credit, discount)
    return n, ("-", charges, credits)


def _lot_terms(lot):
    # Recover the inclusive copy numbers from their sum and product.
    b, c, cents = lot[3:6]
    span = isqrt(b * b - 4 * c)
    return (-b - span) // 2, (-b + span) // 2, cents


def direct(n, expr):
    _, charges, credits = expr
    _, base, checks = charges[1]
    _, foil, ribbon = charges[2]
    _, supplied, discount = credits
    f0, f1, stamp = _lot_terms(foil)
    r0, r1, marker = _lot_terms(ribbon)
    p0, p1, paper = _lot_terms(supplied)
    inspected, quantity = -checks[4], -discount[4]
    total = 0
    for x in range(n):
        price = base
        if x < inspected:
            price += checks[5]
        if f0 <= x <= f1:
            price += stamp
        if r0 <= x <= r1:
            price += marker
        if p0 <= x <= p1:
            price -= paper
        if x >= quantity:
            price -= discount[5]
        total += price
    return total

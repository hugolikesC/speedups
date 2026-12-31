"""Adjust a fruit packhouse ledger in individual pieces of saleable fruit."""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    span = max(0, n - 1)
    first = span * rng.randint(15, 30) // 100
    last = (span * rng.randint(70, 85) + 99) // 100
    change = (n * rng.randint(42, 58) + 50) // 100
    regular = rng.randint(3, 5)
    deep = regular + rng.randint(1, 2)
    shortage = rng.randint(1, 2)
    surplus = rng.randint(1, 2)
    sample = rng.randint(1, 3)

    # The monic quadratic is nonpositive on the deep run, including both ends.
    b = -(first + last)
    c = first * last
    trays = ("if", "<=", 1, b, c, deep, regular)
    correction = ("if", "<", 0, 1, -change, -shortage, surplus)
    withdrawn = ("if", "==", 1, b, c, sample, 0)
    return n, ("-", ("*", trays, correction), withdrawn)


def direct(n, expr):
    _, (_, trays, correction), withdrawn = expr
    _, _, _, b, c, deep, regular = trays
    _, _, _, _, offset, early, late = correction
    change = -offset
    sample = withdrawn[5]

    # Recover the inclusive end crates once. Both tests use these same roots.
    gap = isqrt(b * b - 4 * c)
    first = (-b - gap) // 2
    last = first + gap
    total = 0
    for x in range(n):
        count = deep if first <= x <= last else regular
        total += count * (early if x < change else late)

    if 0 <= first < n:
        total -= sample
    if first != last and 0 <= last < n:
        total -= sample
    return total

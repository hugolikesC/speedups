"""Closed integer formulas over independent, unused tables."""


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    k = len(factors) // 2
    return "*", _product(factors[:k]), _product(factors[k:])


def cases():
    zero = (0, 0, 0, 0)
    edge = (1_000_000, -1_000_000, 7, -5)
    other = (5, 2, -1, 8)
    pair = (zero, edge)
    triple = (other,) * 3
    four = (other, zero, edge, other)

    yield "triplicate", (triple,), 7
    yield "negative", (triple, (edge,), four, pair), -1_000_000
    yield "missing", (triple, (), four, pair), -1_000_000

    yield "subtraction", (pair, triple, four + (zero,)), ("-", 7, ("-", -3, 2))
    yield "cancel", (pair, four), ("-", ("*", -9, -4), ("*", 6, 6))

    # Each step interchanges -4 and 5. The final expression has depth 32.
    deep = -4
    for _ in range(31):
        deep = ("-", 1, deep)
    yield "deep", (pair, triple, pair, (zero,), pair), deep

    # Eight binary factors expand to 256 terms before collection.
    factors = (
        ("-", 9, 7), ("+", 1, 2), ("-", -1, 3), ("-", 4, 1),
        ("-", 0, 1), ("+", 2, 3), ("-", 9, 10), ("+", 1, 1),
    )
    yield "expanded", (pair, four) * 4, _product(factors)

    # Reusing a table object in five slots still gives five independent choices.
    large = _product((-1_000_000,) + (1_000_000,) * 63)
    yield "wide", (pair,) * 5, large

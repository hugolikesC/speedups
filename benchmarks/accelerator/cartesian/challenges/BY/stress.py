"""Independent choices from tables sharing their distinct rows."""


def _field(table, column):
    return ("col", table, column)


def _product(factors):
    result = factors[0]
    for factor in factors[1:]:
        result = ("*", result, factor)
    return result


def cases():
    a, b = (2, 2, -3, 4), (-1, 5, 0, 9)
    left, right = _field(0, 0), _field(1, 0)
    yield "swapped", ((a, a, b), (a, b, b)), ("-", left, right)

    # The middle table has no field in the expression.
    copies = ((a,), (a, a), (a, a, a))
    yield "replicas", copies, ("*", ("-", _field(0, 2), 1), _field(2, 3))

    # Matching marginal distributions hide opposite associations.
    pp, nn = (1, 1, 0, 0), (-1, -1, 0, 0)
    pn, np = (1, -1, 0, 0), (-1, 1, 0, 0)
    base = (pp, nn, pn, np)
    paired = (base + (pp, nn), base + (pn, np))
    yield "joint", paired, (
        "*", ("-", left, right), ("+", _field(0, 1), _field(1, 1))
    )

    low, mid, high = (0, 4, -3, 7), (0, 4, 0, 7), (0, 4, 3, 7)
    wide = (low, high, mid, high, low)
    narrow = (low, mid, mid, mid, high)
    x, y = _field(0, 2), _field(1, 2)
    yield "spread", (wide, narrow), ("-", ("*", x, x), ("*", y, y))

    # Proportional frequencies still describe independent draws.
    original = (a, a, b)
    gap = ("-", _field(0, 1), _field(1, 1))
    yield "scaled", (original, original * 3), ("*", gap, gap)

    plus, minus = (1000000, 8, -2, 1), (-999999, 8, -2, 1)
    opposite = ((plus, plus, minus), (minus, plus, minus))
    yield "oddpower", opposite, _product((("-", left, right),) * 7)

    # A single interior substitution changes only the relative frequencies.
    up, down = (4, 2, 0, 1), (4, 2, 0, -1)
    first = (up, down) * 32
    second = first[:61] + (up,) + first[62:]
    yield "late", (first, second), (
        "*", ("-", _field(0, 3), -5), _field(1, 3)
    )

    # All eight selections are independent, including identical table objects.
    shared = (up, down)
    sources = (shared,) * 4 + (
        (up, up, up, down),
        (up, down, down, down),
        (down, up, down, up),
        (down, up, up, up),
    )
    factors = tuple(("+", 2, _field(i, 3)) for i in range(8))
    yield "eightfold", sources, _product(factors)

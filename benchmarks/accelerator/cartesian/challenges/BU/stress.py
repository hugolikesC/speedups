"""Sign, magnitude and cancellation cases for exact combination sums."""


def _product(factors):
    if len(factors) == 1:
        return factors[0]
    middle = len(factors) // 2
    return ("*", _product(factors[:middle]), _product(factors[middle:]))


def cases():
    m = 1_000_000
    x = ("col", 0, 0)
    y = ("col", 0, 1)
    trio = ((m, m, 0, 1), (-1, -1, 0, 1), (-m, -m, 0, 1))
    pair = ((m, -m, 0, 0), (-m, m - 1, 0, 0))

    # All 64 leaves are literals. Both unused tables still multiply the sum.
    yield "literal", (pair, trio), _product((-m,) * 62 + (m, -1))

    last = ((0, 0, 0, m), (0, 0, 0, -1), (0, 0, 0, -m), (0, 0, 0, -1))
    yield "lastfield", (pair,) * 7 + (last,), _product((("col", 7, 3),) * 64)

    yield "odd", (trio,), _product((x,) * 63)

    opposite = ((m, -m, 0, 0), (-m, m, 0, 0), (-1, 1, 0, 0), (1, -1, 0, 0))
    yield "opposite", (opposite,), ("*", ("-", 0, x), y)

    z = _product((x, y, ("col", 1, 0), ("col", 1, 1)))
    gap = ("-", ("*", ("+", z, 1), ("+", z, -1)), ("*", z, z))
    yield "unitgap", (pair, trio), gap

    difference = ("+", x, ("*", ("col", 1, 0), -1))
    yield "binomial", (trio, trio), _product((difference,) * 8)

    nested = x
    for _ in range(15):
        nested = ("+", ("*", -m, nested), -1)
    yield "nested", (trio,), ("*", -1, nested)

    # Each table's sum of differences is one despite the large individual terms.
    four = ((m, -m, 0, 0), (-m, m, 0, 0), (-1, -1, 0, 0), (0, -1, 0, 0))
    factors = tuple(("-", ("col", i, 0), ("col", i, 1)) for i in range(8))
    yield "balance", (four,) * 4 + (pair,) * 4, ("*", -1, _product(factors))

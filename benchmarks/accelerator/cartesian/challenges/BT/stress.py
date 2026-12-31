"""Small exact sums that distinguish repeated references from fresh choices."""


def _source(*values):
    return tuple((v, -v, 0, v) for v in values)


def cases():
    a, b, c, d = (("col", 0, k) for k in range(4))
    y, z = ("col", 1, 0), ("col", 2, 0)

    # The second factor changes by just one source index.
    source = _source(0, 2, 4)
    centered = ("-", a, 2)
    yield "shared", (source, source), ("+", ("*", centered, centered), ("*", 2, a))
    yield "separate", (source, source), ("+", ("*", centered, ("-", y, 2)), ("*", 2, a))

    rows = ((1, 2, 3, 4), (-3, 5, 1, 2), (2, 6, -2, 0), (1, 2, 3, 4))
    first = ("*", ("+", a, 3), ("-", b, 3))
    second = ("*", ("-", 3, c), ("+", d, 3))
    yield "correlated", (rows,), ("+", first, second)

    # Source zero links two factors whose other inputs are independent.
    tables = (_source(1, 3), _source(-1, 2, 4), _source(0, 5))
    left = ("+", ("*", 2, a), y)
    right = ("-", z, ("*", a, 2))
    yield "woven", tables, ("*", left, right)

    # Two forms of the same product cancel. The constant still repeats.
    delta = ("-", -3, a)
    factored = ("*", delta, ("-", y, -3))
    expanded = ("-", ("*", delta, y), ("*", -3, delta))
    tables = (_source(-3, 0, 8), _source(1, 1, -3, 7), _source(5, 6))
    yield "negative", tables, ("+", ("-", factored, expanded), -3)

    # Eight copies of an eight-leaf factor give 127 nodes and 256 terms.
    pair = ("*", 2, 2)
    power = ("-", ("*", ("*", a, 2), pair), ("*", pair, pair))
    for _ in range(3):
        power = ("*", power, power)
    yield "binomial", (_source(0, 1, 2, 3, 4),), power

    # The field and literal can coincide, but one varies with the chosen row.
    high = ("col", 7, 3)
    deep = high
    for _ in range(15):
        deep = ("*", -1_000_000, ("*", high, deep))
    tables = (_source(0),) * 7 + (_source(-1_000_000, 0, 1_000_000),)
    yield "deep", tables, ("-", deep, -1_000_000)

    # All six table positions reuse the same immutable input.
    x = tuple(("col", t, 0) for t in range(6))
    p = ("+", ("+", x[0], x[1]), x[2])
    q = ("+", x[3], ("+", x[4], x[5]))
    shifted = ("-", ("+", p, 1), ("-", q, 1))
    reordered = ("+", ("-", p, q), ("+", 1, 1))
    yield "sixfold", (_source(-1, 0, 1, 2),) * 6, ("*", shifted, reordered)

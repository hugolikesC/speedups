"""Small Cartesian inputs at the 256-term distribution boundary."""


def _tree(op, terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return op, _tree(op, terms[:mid]), _tree(op, terms[mid:])


def cases():
    fields = tuple(tuple(("col", i, k) for k in range(4)) for i in range(8))
    x, y, z, w = fields[0]

    # Every expansion choice picks a different pair of fields from each table.
    tables = tuple(((a, 2, 1, 1), (a, -1, 1, -2)) for a in range(1, 9))
    minors = tuple(("-", ("*", a, b), ("*", c, d)) for a, b, c, d in fields)
    yield "minors", tables, _tree("*", minors)

    # An eighth power has only nine distinct monomials after collection.
    rows = ((1_000_000, -1_000_000, 0, 0), (1, -1, 0, 0), (1, -1, 0, 0), (7, 7, 0, 0))
    expr = ("-", x, y)
    for _ in range(7):
        expr = ("*", expr, ("-", x, y))
    yield "binomial", (rows,), expr

    # Squaring two conjugate factors twice cancels the odd powers.
    a = ((3, 0, 0, 0), (4, 0, 0, 0), (-3, 0, 0, 0))
    b = ((4, 0, 0, 0), (-4, 0, 0, 0), (3, 0, 0, 0))
    u = fields[1][0]
    pair = ("*", ("+", x, u), ("-", x, u))
    square = ("*", pair, pair)
    yield "conjugates", (a, b), ("*", square, square)

    # Two differently ordered 128-term expansions cancel exactly.
    left = tuple(("+", fields[0][i % 4], i + 1) for i in range(7))
    right = tuple(("+", offset, column) for _, column, offset in reversed(left))
    expr = ("-", _tree("*", left), _tree("*", right))
    yield "permutation", (((2, 3, 5, 7),),), expr

    # Four sums of four terms. The second table supplies multiplicity only.
    a, b, c, d = ("+", x, y), ("-", x, y), ("+", z, w), ("-", z, w)
    contrasts = (("+", a, c), ("+", b, d), ("-", a, c), ("-", b, d))
    rows = ((1, 2, 3, 4), (1, 0, 0, 0), (0, 0, 0, 2), (2, 1, 0, 0), (1, 1, 1, 0))
    yield "contrasts", (rows, ((0, 0, 0, 0),) * 3), _tree("*", contrasts)

    # The extra powers bring the tree to 64 leaves and depth 32.
    expr = _tree("*", (("-", w, z),) * 8)
    for _ in range(21):
        expr = ("*", expr, ("*", w, w))
    for _ in range(6):
        expr = ("*", expr, w)
    yield "depth", (((0, 0, 1, 2), (0, 0, -1, -2), (0, 0, -1, 1)),), expr

    # Eight times eight times four terms, with no referenced sources.
    positive = _tree("+", tuple(range(1, 9)))
    alternating = _tree("+", tuple(("-", i, i - 1) for i in (2, 4, 6, 8)))
    negative = ("-", ("-", 1, 2), ("+", 3, 4))
    unused = ((1, 0, 0, 0),) * 4
    yield "constant", (unused,) * 6, ("*", positive, ("*", alternating, negative))

    # The split leaves three fields of one row on the left and one on the right.
    columns = tuple(column for source in fields for column in source)
    tables = tuple(((i,) * 4, (-i,) * 4) for i in range(1, 9))
    cross = ("*", _tree("+", columns[:15]), _tree("+", columns[15:]))
    yield "split", tables, ("-", cross, 47)

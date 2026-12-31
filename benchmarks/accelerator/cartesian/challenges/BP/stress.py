"""Eight ways to sum horizontally across eight independent row choices."""


def _rows(*values):
    return tuple((v, 0, 0, 0) for v in values)


def _chain(terms):
    total = terms[0]
    for term in terms[1:]:
        total = "+", total, term
    return total


def _balanced(terms):
    if len(terms) == 1:
        return terms[0]
    mid = len(terms) // 2
    return "+", _balanced(terms[:mid]), _balanced(terms[mid:])


def cases():
    ids = range(8)
    cols = tuple(("col", i, 0) for i in ids)
    horizontal = _chain(cols)

    # Each term is repeated by the sizes of the seven other tables.
    tables = tuple(_rows(*range(1, size + 1)) for size in (1, 2, 3, 4) * 2)
    yield "unequal", tables, horizontal

    # The selected field rotates, and physical copies fill 4,096 choices.
    tables = tuple(
        (tuple((-2) ** i if j == i % 4 else 100 * (j + 1) + i for j in range(4)),)
        * (4 if i < 4 else 2)
        for i in ids
    )
    fields = tuple(("col", i, i % 4) for i in reversed(ids))
    yield "copies", tables, _balanced(fields)

    # The unscaled column totals cancel, but the combination total does not.
    tables = (_rows(9), _rows(1, 2, 6)) + tuple(_rows(i, -i) for i in range(2, 8))
    yield "balance", tables, ("-", cols[0], _balanced(cols[1:]))

    # Seven tables disappear algebraically but still supply row choices.
    tables = tuple(_rows(i, i + 5) for i in range(7)) + (_rows(1, 2, 3),)
    yield "vanishing", tables, ("+", 7, ("-", horizontal, _balanced(cols[6::-1])))

    # Read all 32 fields in a single chain reaching depth 32.
    tables = tuple(
        tuple((2 * x + i + 1, 5 * x, -2 * x, 9 * x) for x in (-100000, 100000))
        for i in ids
    )
    total = _chain(tuple(("col", i, j) for j in (0, 1) for i in ids))
    for j in (2, 3):
        for i in ids:
            total = "-", total, ("col", i, j)
    yield "allfields", tables, total

    # Zero first moments leave nonzero diagonal terms in the square.
    tables = tuple(_rows(-1_000_000, 1_000_000) for _ in ids)
    yield "diagonal", tables, ("*", horizontal, ("*", 1_000_000, horizontal))

    # Sixteen terms per factor, with correlated fields inside every row.
    tables = tuple(
        tuple((x, x + 1, 3 * x, x - 2) for x in (-i, i))
        for i in range(1, 9)
    )
    left = _balanced(tuple(("+", ("col", i, 0), ("col", i, 1)) for i in ids))
    right = _chain(tuple(("-", ("col", i, 2), ("col", i, 3)) for i in ids))
    yield "full", tables, ("*", left, right)

    tables = tuple(_rows(i + 1, i + 2) if i != 3 else () for i in ids)
    yield "empty", tables, ("+", 27, horizontal)

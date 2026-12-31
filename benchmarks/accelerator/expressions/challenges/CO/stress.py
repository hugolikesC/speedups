"""Small eight-table joins with alternating comparisons and reused values."""


def _col(table, field=0):
    return "col", table, field


def cases():
    """Yield eight deterministic inputs with two branches rooted at table zero."""
    # Parent and child alternate roles as the larger endpoint on each branch.
    strict = (
        (0, 0, "<", 0),
        (0, 0, ">", 0),
        (1, 0, ">", 0),
        (2, 0, "<", 0),
        (3, 0, "<", 0),
        (4, 0, ">", 0),
        (5, 0, ">", 0),
    )
    inclusive = tuple((p, a, op + "=", b) for p, a, op, b in strict)
    three = tuple((k, 2 * k, 1 - k, 4) for k in (-1, 0, 1))
    tables = (((0, 7, 5, -3),),) + (three,) * 7
    x = ("-", _col(3), _col(4))
    y = ("-", _col(5), _col(6))
    score = ("*", x, ("+", x, y))
    yield "strict", tables, strict, 3, score
    yield "inclusive", tables, inclusive, 3, score

    # Negate the keys, move their fields, duplicate the root and omit one
    # unreachable key from table one. The linear term changes sign.
    fields = (1, 2, 3, 0, 1, 2, 3, 0)
    keys = ((0, 0), (0, 1)) + ((-1, 0, 1),) * 6
    mirror = tuple(
        tuple(
            tuple(-k if j == fields[i] else 100 * i + j + 8 for j in range(4))
            for k in domain
        )
        for i, domain in enumerate(keys)
    )
    reversed_edges = tuple(
        (p, fields[p], ">" if op == "<" else "<", fields[i])
        for i, (p, _, op, _) in enumerate(strict, 1)
    )
    x = ("-", _col(3, fields[3]), _col(4, fields[4]))
    y = ("-", _col(5, fields[5]), _col(6, fields[6]))
    expanded = ("-", ("+", ("*", x, x), ("*", x, y)), x)
    yield "mirror", mirror, reversed_edges, 0, expanded

    # Tables five and seven now both depend on the same field of table three.
    binary = ((1, 1, 12, -7), (0, -1, 13, -9))
    tables = (binary,) * 8
    fork = inclusive[:6]
    shared = ("*", _col(5, 1), _col(7, 1))
    score = ("+", ("*", shared, _col(6, 1)), ("*", shared, _col(4, 1)))
    yield "equality", tables, fork + ((3, 0, "==", 0),), 0, score
    doubled = tables[:6] + (binary * 2, binary)
    yield "exclusion", doubled, fork + ((3, 0, "!=", 0),), 0, score

    # The two factors agree row by row but each sums to zero separately.
    square = ("*", _col(7, 1), ("-", ("*", 2, _col(7)), 1))
    extra = ("*", _col(0, 1), square)
    yield "free", tables, fork + ((3, 2, "*", 3),), 0, ("+", score, extra)

    # Each arm has a completion, but no single root supports both.
    yield "disjoint", tables, strict, 0, ("*", shared, shared)

    # Duplicate physical rows and make every edge pass. Each difference
    # reuses its two selected rows when the entire product is squared.
    tables = tuple(
        ((k, -1_000_000, 7, -9), (k, 1_000_000, 7, -9)) * (2 if i < 4 else 1)
        for i, k in enumerate((0, 1, -1, -1, 1, 1, -1, -1))
    )
    a = ("-", _col(5, 1), _col(6, 1))
    b = ("-", _col(3, 1), _col(4, 1))
    c = ("-", _col(7, 1), _col(2, 1))
    product = ("*", ("*", a, b), c)
    yield "square", tables, strict, 3, ("*", product, product)

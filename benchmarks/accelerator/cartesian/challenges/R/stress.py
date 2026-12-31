"""Four pairs of inputs with identical column distributions within each pair."""


def cases():
    x, y, z, w = (("col", 0, i) for i in range(4))

    # Repeated nonzero rows must retain their multiplicity.
    values = (-2, -1, -1, 0, 1, 1, 2)
    dot = ("*", x, y)
    yield "aligned", (tuple((v, v, -v, -v) for v in values),), dot
    yield "reversed", (tuple((v, -v, -v, v) for v in values),), dot

    # Matching second moments still leave a third-degree product undetermined.
    m = 1_000_000
    points = ((-m, m), (m, m), (-m, 0), (m, 0), (0, -m), (0, -m))
    outer = tuple((a, b, -a, a) for a, b in points)
    inner = tuple((a, -b, -a, a) for a, b in points)
    unused = tuple((v, v, v, v) for v in (-m, 0, m))
    spread = ("-", x, z)
    third = ("*", ("*", spread, y), spread)
    yield "outer", (outer, unused), third
    yield "inner", (inner, unused), third

    # Any three columns have identical joint distributions across the pair.
    signs = (-1, 1)
    even = tuple((a, b, c, a*b*c) for a in signs for b in signs for c in signs)
    odd = tuple((a, b, c, -d) for a, b, c, d in even)
    gate = ("*", ("*", ("+", 1, x), ("+", 1, y)), ("*", ("+", 1, z), ("+", 1, w)))
    square = ("*", gate, gate)
    yield "even", (even,), square
    yield "odd", (odd,), square

    # A second occurrence of the same table is an independent row choice.
    levels = (-2, -1, 1, 2)
    rows = tuple((a, -a if j == 0 else a, c, -c)
                 for a in levels for j in range(4) for c in levels)
    reflected = tuple((a, -b, c, d) for a, b, c, d in rows)
    det = ("-", ("*", x, ("col", 1, 1)), ("*", y, ("col", 1, 0)))
    area = ("*", det, det)
    yield "twice", (rows, rows), area
    yield "reflected", (rows, reflected), area

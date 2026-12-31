"""Small exact sums with shared arithmetic and signed cancellation."""


def cases():
    movements = ((7, -3, 0, 2), (7, -3, 0, 2), (-2, 6, 1, 0), (0, -4, 1, 0))
    source = "sum((row[0] + row[1]) * (row[0] - row[1]) - (row[0] + row[1]) * row[0] + (row[0] + row[1]) * row[1] for row in movements)"
    expected = sum(
        (row[0] + row[1]) * (row[0] - row[1])
        - (row[0] + row[1]) * row[0] + (row[0] + row[1]) * row[1]
        for row in movements
    )
    yield "vanish", source, {"movements": movements}, expected

    items = ((7, 1, -3, 0), (7, 1, -3, 0), (-5, 2, 1000000, 1), (3, 7, 9, 0))
    rates = ((1, 4, 5, 0), (1, 4, 5, 0), (2, -2, 9, 0), (9, 1, 5, 0))
    source = "sum((a[0] - b[1]) * a[2] - (a[0] - b[1]) * (a[2] - 1) for a in items for b in rates if b[0] == a[1])"
    expected = sum(
        (a[0] - b[1]) * a[2] - (a[0] - b[1]) * (a[2] - 1)
        for a in items for b in rates if b[0] == a[1]
    )
    yield "balance", source, {"items": items, "rates": rates}, expected

    entries = ((7, 2, 0, 0), (-5, 3, 0, 0), (9, 5, 0, 0))
    bands = ((-3, 2, 0, 0), (6, 3, 0, 0), (6, 3, 0, 0))
    tags = ((2, 0, 0, 0), (3, 0, 0, 0), (3, 0, 0, 0), (7, 0, 0, 0))
    source = "sum((p[0] - q[0]) * (p[0] - q[0]) + (q[0] - p[0]) * (p[0] - q[0]) - 2 for p in entries for q in bands if p[1] <= q[1] for r in tags if r[0] != q[1])"
    expected = sum(
        (p[0] - q[0]) * (p[0] - q[0]) + (q[0] - p[0]) * (p[0] - q[0]) - 2
        for p in entries for q in bands if p[1] <= q[1] for r in tags if r[0] != q[1]
    )
    yield "mirror", source, {"entries": entries, "bands": bands, "tags": tags}, expected

    samples = ((1, 1000000, 9, 2), (2, -1000000, 0, 1), (3, 700000, 0, 0))
    targets = ((1, 999999, 1, 0), (1, 999999, 1, 0), (2, -999998, 1, 0), (3, 700000, 1, 0))
    source = "sum((x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1]) for x in samples for y in targets if x[0] == y[0])"
    expected = sum(
        (x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1])
        * (x[1] - y[1]) * (x[1] - y[1]) * (x[1] - y[1])
        for x in samples for y in targets if x[0] == y[0]
    )
    yield "sixth", source, {"samples": samples, "targets": targets}, expected

    bases = ((2, 14, 0, 1), (3, -19, 2, 3))
    changes = ((1, 9, -2, 0), (2, 8, 1, 0), (2, 8, 1, 0))
    incomes = ((1, 3, 0, 0), (2, -2, 0, 0))
    expenses = ((1, -2, 0, 0), (2, 1, 0, 0))
    source = "sum((a[1] * b[1] - c[1] * d[1]) * (a[1] * b[1] + c[1] * d[1]) - (a[1] * b[1]) * (a[1] * b[1]) for a in bases for b in changes if b[0] < a[0] for c in incomes for d in expenses if c[0] >= d[0])"
    expected = sum(
        (a[1] * b[1] - c[1] * d[1]) * (a[1] * b[1] + c[1] * d[1])
        - (a[1] * b[1]) * (a[1] * b[1])
        for a in bases for b in changes if b[0] < a[0]
        for c in incomes for d in expenses if c[0] >= d[0]
    )
    yield "coupled", source, {
        "bases": bases, "changes": changes, "incomes": incomes, "expenses": expenses
    }, expected

    readings = ((1, 3, 5, 0), (2, 4, 4, 0))
    references = ((1, 2, 3, 0), (2, 6, 4, 0))
    weights = ((0, 3, 2, 0), (0, 3, -2, 0), (0, 4, 3, 0), (0, 4, -1, 0))
    source = "sum((-7 * (u[2] - v[1]) + (u[2] - v[1]) * 6) * w[2] for u in readings for v in references if v[0] == u[0] for w in weights if w[1] >= v[2])"
    expected = sum(
        (-7 * (u[2] - v[1]) + (u[2] - v[1]) * 6) * w[2]
        for u in readings for v in references if v[0] == u[0]
        for w in weights if w[1] >= v[2]
    )
    yield "signed", source, {
        "readings": readings, "references": references, "weights": weights
    }, expected

    starts = ((3, -8, 0, 0), (5, 14, 0, 0))
    stops = ((2, 5, 0, 0), (1, 6, 0, 0))
    adjustments = ()
    source = "sum((x[1] + y[1]) * (z[1] - 5) - (x[1] + y[1]) * z[1] for x in starts for y in stops if x[0] >= y[0] for z in adjustments)"
    expected = sum(
        (x[1] + y[1]) * (z[1] - 5) - (x[1] + y[1]) * z[1]
        for x in starts for y in stops if x[0] >= y[0] for z in adjustments
    )
    yield "empty", source, {
        "starts": starts, "stops": stops, "adjustments": adjustments
    }, expected

    A = ((-1, -1000000, 1, 0), (1, 1000000, 1, 0))
    B = ((-1, -1000000, 2, 0), (1, 1000000, 2, 0))
    C = ((-1, -1000000, 3, 0), (1, 1000000, 3, 0))
    D = ((-1, -1000000, 4, 0), (1, 1000000, 4, 0))
    E = ((-1, -1000000, 5, 0), (1, 1000000, 5, 0))
    F = ((-1, -1000000, 6, 0), (1, 1000000, 6, 0))
    G = ((-1, -1000000, 7, 0), (1, 1000000, 7, 0))
    H = ((-1, 13, 0, 0), (0, -9, 0, 0), (1, 1000000, 0, 0), (2, -1000000, 0, 0)) * 4
    source = "sum(a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1] - a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * (h[1] - 1) for a in A for b in B if b[0] == a[0] for c in C if c[0] == b[0] for d in D if d[0] == c[0] for e in E if e[0] == d[0] for f in F if f[0] == e[0] for g in G if g[0] == f[0] for h in H if h[0] > g[0])"
    expected = sum(
        a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * h[1]
        - a[1] * b[1] * c[1] * d[1] * e[1] * f[1] * g[1] * (h[1] - 1)
        for a in A for b in B if b[0] == a[0] for c in C if c[0] == b[0]
        for d in D if d[0] == c[0] for e in E if e[0] == d[0]
        for f in F if f[0] == e[0] for g in G if g[0] == f[0] for h in H if h[0] > g[0]
    )
    yield "tower", source, {
        "A": A, "B": B, "C": C, "D": D, "E": E, "F": F, "G": G, "H": H
    }, expected

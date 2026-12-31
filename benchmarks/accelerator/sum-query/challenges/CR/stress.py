"""Eight small sums in which all eight sources affect the selection."""


def _keys(*values):
    return tuple((value, 0, 0, 0) for value in values)


def _tables(A, B, C, D, E, F, G, H):
    return dict(A=A, B=B, C=C, D=D, E=E, F=F, G=G, H=H)


def cases():
    # Seven independent multiplicities. Only the final row supplies a value.
    A = _keys(1, 2, 3, 4)
    B = _keys(7, 7)
    C = _keys(-2, 3)
    D = _keys(0, 1)
    E = _keys(8, 9)
    F = _keys(6, 6)
    G = _keys(1, 1, 2, 2)
    H = ((3, 1, 0, 8), (3, 1, 0, 8), (5, 2, 0, -3), (6, 1, 0, -4))
    source = "sum(h[3] for a in A for b in B for c in C for d in D for e in E for f in F for g in G for h in H)"
    expected = sum(
        h[3] for a in A for b in B for c in C for d in D
        for e in E for f in F for g in G for h in H
    )
    yield "multiplicity", source, _tables(A, B, C, D, E, F, G, H), expected

    # D supplies no fields, yet removing it would change the result.
    A = ((1, 5, 0, 0), (2, 7, 0, 0))
    B = _keys(1, 2)
    C = _keys(-1, 2)
    D = ()
    E = _keys(2, 3)
    F = _keys(8, 8)
    G = _keys(1, 4)
    H = ((2, 0, 0, 3), (3, 0, 0, 4))
    source = "sum(a[1] * h[3] - 5 for a in A for b in B if b[0] == a[0] for c in C for d in D for e in E if e[0] != b[0] for f in F for g in G if g[0] > c[0] for h in H if h[0] <= e[0])"
    expected = sum(
        a[1] * h[3] - 5
        for a in A for b in B if b[0] == a[0]
        for c in C for d in D for e in E if e[0] != b[0]
        for f in F for g in G if g[0] > c[0] for h in H if h[0] <= e[0]
    )
    yield "emptygap", source, _tables(A, B, C, D, E, F, G, H), expected

    # A repeated link carries two copies of the first endpoint product.
    A = ((1, 10, 0, 3), (2, 20, 0, -2), (3, 90, 0, 17))
    B = ((10, 30, 0, 9), (10, 30, 0, 9), (20, 40, 0, -8))
    C = ((30, 50, 0, 0), (40, 60, 0, 0))
    D = ((50, 70, 0, 0), (60, 80, 0, 0))
    E = ((70, 11, 0, 0), (80, 12, 0, 0))
    F = ((11, 13, 0, 0), (12, 14, 0, 0))
    G = ((13, 15, 0, 0), (14, 16, 0, 0))
    H = ((15, 0, 0, 5), (16, 0, 0, 7), (17, 0, 0, 500))
    source = "sum(a[3] * h[3] for a in A for b in B if a[1] == b[0] for c in C if c[0] == b[1] for d in D if c[1] == d[0] for e in E if e[0] == d[1] for f in F if e[1] == f[0] for g in G if g[0] == f[1] for h in H if g[1] == h[0])"
    expected = sum(
        a[3] * h[3] for a in A
        for b in B if a[1] == b[0] for c in C if c[0] == b[1]
        for d in D if c[1] == d[0] for e in E if e[0] == d[1]
        for f in F if e[1] == f[0] for g in G if g[0] == f[1]
        for h in H if g[1] == h[0]
    )
    yield "relay", source, _tables(A, B, C, D, E, F, G, H), expected

    # The arithmetic is constant. All six comparisons encounter ties.
    A = _keys(0, 2)
    B = _keys(-1, 0)
    C = _keys(0, 2)
    D = _keys(1, 2, 3)
    E = _keys(0, 2)
    F = _keys(0, 1, 1)
    G = _keys(0, 2)
    H = _keys(0, 0, 2)
    source = "sum(-3 for a in A for b in B if b[0] < a[0] for c in C if a[0] <= c[0] for d in D if d[0] > a[0] for e in E if a[0] >= e[0] for f in F if f[0] != a[0] for g in G if a[0] == g[0] for h in H if h[0] >= a[0])"
    expected = sum(
        -3 for a in A
        for b in B if b[0] < a[0] for c in C if a[0] <= c[0]
        for d in D if d[0] > a[0] for e in E if a[0] >= e[0]
        for f in F if f[0] != a[0] for g in G if a[0] == g[0]
        for h in H if h[0] >= a[0]
    )
    yield "star", source, _tables(A, B, C, D, E, F, G, H), expected

    # Several independent components contribute counts, sums or both.
    A = _keys(1, 2)
    B = _keys(1, 2, 2)
    C = _keys(0, 1)
    D = ((0, 0, 6, 3), (1, 0, 2, 3))
    E = _keys(0, 1)
    F = ((0, 2, 0, 0), (1, -1, 0, 0))
    G = ((0, 0, 0, 5), (1, 0, 0, -2))
    H = _keys(4, 4)
    source = "sum((d[2] - d[3]) * f[1] + g[3] for a in A for b in B if b[0] != a[0] for c in C for d in D if d[0] <= c[0] for e in E for f in F if e[0] == f[0] for g in G if g[0] >= e[0] for h in H)"
    expected = sum(
        (d[2] - d[3]) * f[1] + g[3]
        for a in A for b in B if b[0] != a[0]
        for c in C for d in D if d[0] <= c[0]
        for e in E for f in F if e[0] == f[0]
        for g in G if g[0] >= e[0] for h in H
    )
    yield "islands", source, _tables(A, B, C, D, E, F, G, H), expected

    # Both joins in the final component have pairs, but no common middle row.
    A = _keys(3, 5)
    B = _keys(1, 3)
    C = _keys(0, 2)
    D = _keys(4, 5)
    E = _keys(-4, -5)
    F = _keys(1, 3)
    G = _keys(2, 1)
    H = _keys(1, 1)
    source = "sum(a[0] * b[0] + c[0] * d[0] - e[0] for a in A for b in B if a[0] >= b[0] for c in C for d in D if c[0] < d[0] for e in E for f in F for g in G if g[0] == f[0] for h in H if h[0] != g[0])"
    expected = sum(
        a[0] * b[0] + c[0] * d[0] - e[0]
        for a in A for b in B if a[0] >= b[0]
        for c in C for d in D if c[0] < d[0]
        for e in E for f in F for g in G if g[0] == f[0]
        for h in H if h[0] != g[0]
    )
    yield "blocked", source, _tables(A, B, C, D, E, F, G, H), expected

    # B cancels in one term and still multiplies G's joint product.
    A = ((1, 6, 0, 0), (2, 5, 0, 0))
    B = ((1, 0, 0, -4), (1, 0, 0, 4), (2, 0, 0, 10))
    C = _keys(1, 1)
    D = _keys(3, 4)
    E = _keys(3, 3)
    F = _keys(1, 3)
    G = ((1, 3, -2, 0), (1, -3, 2, 0))
    H = _keys(1, 1)
    source = "sum(a[1] * b[3] + c[0] * d[0] * e[0] * f[0] * g[1] * g[2] * h[0] for a in A for b in B if b[0] == a[0] for c in C if c[0] == a[0] for d in D for e in E if e[0] == d[0] for f in F if f[0] < e[0] for g in G if g[0] == f[0] for h in H if h[0] <= g[0])"
    expected = sum(
        a[1] * b[3] + c[0] * d[0] * e[0] * f[0] * g[1] * g[2] * h[0]
        for a in A for b in B if b[0] == a[0] for c in C if c[0] == a[0]
        for d in D for e in E if e[0] == d[0] for f in F if f[0] < e[0]
        for g in G if g[0] == f[0] for h in H if h[0] <= g[0]
    )
    yield "balanced", source, _tables(A, B, C, D, E, F, G, H), expected

    # Six binomials give 64 terms before collection. Two tables only filter.
    A = ((1, 999999, 0, 0), (2, -1, 0, 0))
    B = ((1, -999998, 0, 0), (1, -999998, 0, 0))
    C = ((2, 999997, 0, 0), (2, -3, 0, 0))
    D = ((0, -999996, 0, 0), (1, 1000000, 0, 0))
    E = ((0, 999995, 0, 0),)
    F = ((2, -999994, 0, 0),)
    G = _keys(1, 1, 0)
    H = _keys(0, 0, -1)
    source = "sum((a[1] + 1) * (b[1] - 2) * (c[1] + 3) * (d[1] - 4) * (e[1] + 5) * (f[1] - 6) for a in A for b in B for c in C for d in D for e in E for f in F if f[0] == c[0] for g in G if g[0] == b[0] for h in H if h[0] >= d[0])"
    expected = sum(
        (a[1] + 1) * (b[1] - 2) * (c[1] + 3) * (d[1] - 4) * (e[1] + 5) * (f[1] - 6)
        for a in A for b in B for c in C for d in D for e in E
        for f in F if f[0] == c[0] for g in G if g[0] == b[0]
        for h in H if h[0] >= d[0]
    )
    yield "expanded", source, _tables(A, B, C, D, E, F, G, H), expected

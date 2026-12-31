"""Small exact sums with sibling clauses that consult different columns."""


def cases():
    P = ((1, 2, 3, 0), (2, 1, -2, 0), (1, 1, 2, 0))
    A = ((1, 5, 0, 0), (1, 5, 0, 0), (2, -1, 0, 0))
    B = ((7, 0, 2, 0), (4, 0, 1, 0))
    yield (
        "crossed",
        "sum(p[2] * (a[1] - b[0]) for p in P for a in A if a[0] == p[0] for b in B if p[1] == b[2])",
        {"P": P, "A": A, "B": B},
        sum(
            p[2] * (a[1] - b[0])
            for p in P
            for a in A if a[0] == p[0]
            for b in B if p[1] == b[2]
        ),
    )

    P = ((0, 1, -1, 2), (1, 0, 0, 0), (1, 1, 1, 1))
    A = ((0, 0, -1, 0), (0, 0, 0, 0), (0, 0, 1, 0))
    B = ((0, 0, 0, 0), (0, 0, 0, 1), (0, 0, 0, 2))
    C = ((-1, 0, 0, 0), (0, 0, 0, 0), (1, 0, 0, 0))
    D = ((0, 0, 0, 0), (0, 1, 0, 0), (0, 2, 0, 0))
    yield (
        "edges",
        "sum(1 for p in P for a in A if a[2] < p[0] for b in B if p[1] <= b[3] for c in C if c[0] > p[2] for d in D if p[3] >= d[1])",
        {"P": P, "A": A, "B": B, "C": C, "D": D},
        sum(
            1
            for p in P
            for a in A if a[2] < p[0]
            for b in B if p[1] <= b[3]
            for c in C if c[0] > p[2]
            for d in D if p[3] >= d[1]
        ),
    )

    P = ((0, 4, -1, 8), (0, 4, -1, 8), (0, 5, 2, 9), (0, 6, 2, 8))
    U = ((7, -1, 0, 0), (5, 2, 0, 0), (-2, 2, 0, 0))
    V = ((8, -3, 0, 0), (8, 1, 0, 0), (9, 4, 0, 0))
    W = ((0, 0, 4, -2), (0, 0, 4, 3), (0, 0, 5, 6))
    yield (
        "holes",
        "sum((u[0] + v[1]) * w[3] for p in P for u in U if p[2] != u[1] for v in V if v[0] == p[3] for w in W if w[2] != p[1])",
        {"P": P, "U": U, "V": V, "W": W},
        sum(
            (u[0] + v[1]) * w[3]
            for p in P
            for u in U if p[2] != u[1]
            for v in V if v[0] == p[3]
            for w in W if w[2] != p[1]
        ),
    )

    P = ((1, 4, 7, 0), (1, 5, -1, 0), (2, 4, 2, 0))
    A = ((1, 2, 3, 2), (1, 3, 2, -1), (1, 3, 3, 4), (2, 2, 2, 3))
    C = ((5, 0, 2, 0), (-2, 0, 3, 0))
    B = ((4, 0, 2, 0), (5, 0, -2, 0), (4, 0, 3, 0))
    D = ((4, 2, 0, 0), (6, 3, 0, 0))
    yield (
        "interleaved",
        "sum((p[2] - b[2]) * a[3] * (c[0] + d[0]) for p in P for a in A if p[0] == a[0] for c in C if a[1] == c[2] for b in B if b[0] == p[1] for d in D if d[1] == a[2])",
        {"P": P, "A": A, "C": C, "B": B, "D": D},
        sum(
            (p[2] - b[2]) * a[3] * (c[0] + d[0])
            for p in P
            for a in A if p[0] == a[0]
            for c in C if a[1] == c[2]
            for b in B if b[0] == p[1]
            for d in D if d[1] == a[2]
        ),
    )

    P = ((0, 1, 0, 2), (0, 2, 0, 1))
    A = ((1, 5, 0, 0), (2, -2, 0, 0))
    Q = ((2, 0, 7, 0), (1, 0, 8, 0))
    B = ((0, 0, -3, 7), (0, 0, 5, 8))
    C = ((1, 2, 0, 0), (2, -1, 0, 0))
    D = ((0, 0, 2, 0), (1, 0, 1, 0))
    yield (
        "islands",
        "sum((a[1] - c[1]) * (b[2] + d[2]) for p in P for a in A if a[0] == p[1] for q in Q for b in B if q[2] == b[3] for c in C if p[3] >= c[0] for d in D if d[0] < q[0])",
        {"P": P, "A": A, "Q": Q, "B": B, "C": C, "D": D},
        sum(
            (a[1] - c[1]) * (b[2] + d[2])
            for p in P
            for a in A if a[0] == p[1]
            for q in Q
            for b in B if q[2] == b[3]
            for c in C if p[3] >= c[0]
            for d in D if d[0] < q[0]
        ),
    )

    P = ((2, 3, -1, 7), (1, 3, 1, -2))
    A = ((0, 0, 1, 5), (0, 0, 2, 4))
    C = ()
    B = ((3, 0, 0, 3), (3, 0, 0, -1))
    yield (
        "vacant",
        "sum(p[3] + a[3] * b[3] for p in P for a in A if a[2] <= p[0] for c in C if c[1] != p[2] for b in B if b[0] == p[1])",
        {"P": P, "A": A, "C": C, "B": B},
        sum(
            p[3] + a[3] * b[3]
            for p in P
            for a in A if a[2] <= p[0]
            for c in C if c[1] != p[2]
            for b in B if b[0] == p[1]
        ),
    )

    P = ((1, 2, 3, 4), (2, 1, 3, 4), (2, 2, 1, 4), (2, 2, 3, 1))
    A = ((2, 9, 0, 0),)
    B = ((2, 5, 0, 0),)
    C = ((3, 6, 0, 0),)
    D = ((4, 8, 0, 0),)
    yield (
        "disjoint",
        "sum(a[1] * b[1] + c[1] * d[1] for p in P for a in A if p[0] == a[0] for b in B if b[0] == p[1] for c in C if p[2] == c[0] for d in D if d[0] == p[3])",
        {"P": P, "A": A, "B": B, "C": C, "D": D},
        sum(
            a[1] * b[1] + c[1] * d[1]
            for p in P
            for a in A if p[0] == a[0]
            for b in B if b[0] == p[1]
            for c in C if p[2] == c[0]
            for d in D if d[0] == p[3]
        ),
    )

    P = ((1, -1, 0, 2), (-1, 1, 2, 0))
    A = ((1, 999999, 0, 0), (-1, 1, 0, 0))
    B = ((-1, -1000000, 0, 0), (1, 2, 0, 0))
    C = ((0, 2, 3, 0), (2, 3, 0, 0))
    D = ((2, 13, 0, 0), (0, 3, 0, 0))
    E = ((-1, 2, 0, 0), (1, 5, 0, 0))
    F = ((0, 3, 0, 0), (2, -1, 0, 0))
    G = ((0, 3, 0, 0), (2, 8, 0, 0))
    yield (
        "wide",
        "sum((a[1] + p[0]) * (b[1] - p[1]) * (c[1] + f[1]) * (d[1] - g[1]) * (e[1] + c[2]) * (a[1] - b[1]) for p in P for a in A if a[0] == p[0] for b in B if b[0] == p[1] for c in C if c[0] == p[2] for d in D if d[0] == p[3] for e in E if e[0] != p[0] for f in F if f[0] >= p[2] for g in G if p[1] < g[0])",
        {"P": P, "A": A, "B": B, "C": C, "D": D, "E": E, "F": F, "G": G},
        sum(
            (a[1] + p[0]) * (b[1] - p[1]) * (c[1] + f[1])
            * (d[1] - g[1]) * (e[1] + c[2]) * (a[1] - b[1])
            for p in P
            for a in A if a[0] == p[0]
            for b in B if b[0] == p[1]
            for c in C if c[0] == p[2]
            for d in D if d[0] == p[3]
            for e in E if e[0] != p[0]
            for f in F if f[0] >= p[2]
            for g in G if p[1] < g[0]
        ),
    )

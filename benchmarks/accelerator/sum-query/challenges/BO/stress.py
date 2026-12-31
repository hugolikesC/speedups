"""Two internally joined groups plus a free choice in each expression."""


def cases():
    # Even a constant needs the multiplicities of all three groups.
    A = ((1, 0, 0, 0), (2, 0, 0, 0), (1, 0, 0, 0))
    B = ((0, 0, 0, 1), (0, 0, 0, 1), (0, 0, 0, 2), (0, 0, 0, 3))
    C = ((0, 0, -1, 0), (0, 0, 0, 0), (0, 0, 1, 0))
    D = ((-1, 0, 0, 0), (0, 0, 0, 0), (0, 0, 0, 0))
    E = ((7, 0, 0, 0), (7, 0, 0, 0), (-3, 0, 0, 0))
    yield (
        "copies",
        "sum(-3 for a in A for b in B if a[0] == b[3] for e in E for c in C for d in D if d[0] == c[2])",
        {"A": A, "B": B, "E": E, "C": C, "D": D},
        sum(-3 for a in A for b in B if a[0] == b[3]
            for e in E for c in C for d in D if d[0] == c[2]),
    )

    # The free table comes first. Both pairs are interleaved.
    A = ((3, 0, 0, 0), (-2, 0, 2, 0))
    B = ((2, 1, 0, 0), (5, 2, 0, 0), (-1, 3, 0, 0))
    C = ((0, 4, 0, 0), (2, -1, 0, 0))
    D = ((0, 0, 1, 0), (1, 0, -2, 0), (2, 0, 3, 0))
    E = ((-3, 0, 0, 0), (2, 0, 0, 0))
    yield (
        "cross",
        "sum((a[0] - c[1]) * (b[0] + d[2]) + e[0] for e in E for a in A for c in C for b in B if b[1] > a[2] for d in D if c[0] >= d[0])",
        {"E": E, "A": A, "C": C, "B": B, "D": D},
        sum((a[0] - c[1]) * (b[0] + d[2]) + e[0]
            for e in E for a in A for c in C
            for b in B if b[1] > a[2] for d in D if c[0] >= d[0]),
    )

    # Two zero-sum columns still have a positive sum of paired products.
    A = ((1, 0, 0, 0), (2, 1, 0, 0))
    B = ((1, 3, 0, 0), (1, -1, 0, 0), (2, 5, 0, 0))
    C = ((0, 0, 2, 0), (1, 0, -2, 0), (1, 0, -2, 0))
    D = ((0, -1, 0, 0), (2, 3, 0, 0))
    E = ((1, 4, 0, 0), (2, -2, 0, 0))
    F = ((2, 3, 0, 0), (-2, -3, 0, 0), (0, 0, 0, 0))
    yield (
        "pairs",
        "sum((b[1] - c[2]) * (d[1] + e[1]) * f[0] * f[1] for a in A for b in B if a[0] == b[0] for c in C if c[0] != a[1] for d in D for e in E if d[0] <= e[0] for f in F)",
        {"A": A, "B": B, "C": C, "D": D, "E": E, "F": F},
        sum((b[1] - c[2]) * (d[1] + e[1]) * f[0] * f[1]
            for a in A for b in B if a[0] == b[0]
            for c in C if c[0] != a[1] for d in D
            for e in E if d[0] <= e[0] for f in F),
    )

    # Opposite weights cancel only the first summand.
    X = ((0, 2, 0, 0), (1, 4, 0, 0))
    Y = ((0, 1, 0, 0), (1, 3, 0, 0), (2, -1, 0, 0))
    W = ((-7, 0, 0, 0), (7, 0, 0, 0))
    R = ((0, 6, 0, 0), (0, 6, 0, 0))
    S = ((6, 0, 0, 0), (6, 2, 0, 0), (5, 3, 0, 0))
    T = ((0, 0, 5, 0), (1, 0, -2, 0), (2, 0, 1, 0))
    yield (
        "cancel",
        "sum(x[1] * t[2] * w[0] + y[1] - t[2] for x in X for y in Y if x[0] < y[0] for w in W for r in R for s in S if r[1] == s[0] for t in T if s[1] >= t[0])",
        {"X": X, "Y": Y, "W": W, "R": R, "S": S, "T": T},
        sum(x[1] * t[2] * w[0] + y[1] - t[2]
            for x in X for y in Y if x[0] < y[0] for w in W
            for r in R for s in S if r[1] == s[0] for t in T if s[1] >= t[0]),
    )

    # Both children find a parent, but never the same parent.
    A = ((0, 3, 0, 0), (1, -2, 0, 0))
    B = ((0, 1, 0, 0), (0, 2, 0, 0))
    C = ((0, 0, 10, 0), (2, 0, 30, 0))
    D = ((0, 0, 0, 0), (0, 0, 0, 0))
    E = ((0, 20, 0, 0),)
    F = ((0, 0, 5, 0), (0, 0, 2, 0))
    yield (
        "orphan",
        "sum(7 + a[1] * f[2] for c in C for a in A for d in D if d[0] == c[0] for f in F for b in B if b[1] >= a[0] for e in E if c[2] > e[1])",
        {"C": C, "A": A, "D": D, "F": F, "B": B, "E": E},
        sum(7 + a[1] * f[2] for c in C for a in A
            for d in D if d[0] == c[0] for f in F
            for b in B if b[1] >= a[0] for e in E if c[2] > e[1]),
    )

    # An unused independent table can eliminate all contributions.
    P = ((1, 2, 0, 0), (2, 3, 0, 0))
    Q = ((1, 1, 0, 0), (3, 4, 0, 0))
    U = ((2, 6, 0, 0),)
    V = ((1, -1, 0, 0), (2, -2, 0, 0))
    Z = ()
    yield (
        "vacant",
        "sum((p[1] + q[1]) * (u[1] - v[1]) for p in P for u in U for q in Q if p[0] != q[0] for v in V if v[0] <= u[0] for z in Z)",
        {"P": P, "U": U, "Q": Q, "V": V, "Z": Z},
        sum((p[1] + q[1]) * (u[1] - v[1]) for p in P for u in U
            for q in Q if p[0] != q[0] for v in V if v[0] <= u[0] for z in Z),
    )

    # Eight sources, with six large factors and a signed free choice.
    m = 1_000_000
    A = ((0, 0, 0, m), (1, 0, 0, m))
    B = ((1, 1, 0, -m), (2, 2, 0, -m))
    C = ((0, 1, 0, m), (0, 2, 0, m))
    D = ((0, 0, 1, m), (1, 0, 2, m))
    E = ((0, 0, 0, m), (1, 1, 0, m))
    F = ((0, 0, 0, m), (0, 1, 0, m))
    G = ((0, 1, 0, m), (0, 2, 0, m))
    H = ((0, 0, 0, -m), (0, 0, 0, m), (0, 0, 0, -m))
    yield (
        "large",
        "sum((a[3] - b[3]) * c[3] * (d[3] + e[3]) * f[3] * g[3] * h[3] for d in D for a in A for e in E if d[0] == e[1] for h in H for b in B if b[1] > a[0] for f in F if f[1] != e[0] for c in C if c[1] <= b[0] for g in G if g[1] >= d[2])",
        {"D": D, "A": A, "E": E, "H": H, "B": B, "F": F, "C": C, "G": G},
        sum((a[3] - b[3]) * c[3] * (d[3] + e[3]) * f[3] * g[3] * h[3]
            for d in D for a in A for e in E if d[0] == e[1] for h in H
            for b in B if b[1] > a[0] for f in F if f[1] != e[0]
            for c in C if c[1] <= b[0] for g in G if g[1] >= d[2]),
    )

    # The final edge changes multiplicity even though f is absent from the sum.
    bits = ((0, 1, -1, 0), (1, -1, 1, 1))
    A = B = C = D = bits * 2
    E = F = G = bits
    yield (
        "expand",
        "sum((a[0] + 1) * (b[0] + 1) * (c[0] + 1) * (d[0] + 1) * (e[0] + 1) * (g[3] + 1) for a in A for d in D for g in G for b in B if b[0] == a[0] for e in E if e[0] != d[0] for c in C if c[0] >= a[0] for f in F if f[0] <= e[0])",
        {"A": A, "D": D, "G": G, "B": B, "E": E, "C": C, "F": F},
        sum((a[0] + 1) * (b[0] + 1) * (c[0] + 1)
            * (d[0] + 1) * (e[0] + 1) * (g[3] + 1)
            for a in A for d in D for g in G for b in B if b[0] == a[0]
            for e in E if e[0] != d[0] for c in C if c[0] >= a[0]
            for f in F if f[0] <= e[0]),
    )

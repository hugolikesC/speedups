"""Repeated join keys along paths, across branches and in independent trees."""


def cases():
    A = ((3, 4, 1, 0), (3, 4, 1, 0), (7, 2, 1, 0))
    B = ((3, -1, 0, 0), (3, 2, 0, 0), (7, 5, 0, 0), (9, -1, 0, 0))
    C = ((3, 0, 2, 0), (3, 0, 3, 0), (7, 0, -1, 0))
    D = ((3, 0, 0, 1), (3, 0, 0, 1), (7, 0, 0, -2))
    yield (
        "relay",
        "sum((a[1] + b[1]) * c[2] - d[3] for a in A for b in B if a[0] == b[0] for c in C if c[0] == b[0] for d in D if d[0] == c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((a[1] + b[1]) * c[2] - d[3]
            for a in A for b in B if a[0] == b[0]
            for c in C if c[0] == b[0] for d in D if d[0] == c[0]),
    )

    A = ((5, 0, 1, 0), (8, 0, 1, 0), (-1, 0, 2, 0))
    B = ((2, 1, 0, 4), (9, 1, 0, 5), (-2, 2, 0, 4), (1, 1, 0, 7))
    C = ((7, 4, 0, 3), (8, 4, 0, -2), (7, 5, 0, 1), (6, 7, 0, 2))
    D = ((0, 2, 7, 0), (0, 1, 7, 0), (0, -3, 8, 0))
    yield (
        "switch",
        "sum((a[0] - b[0]) * (c[3] + d[1]) for a in A for b in B if b[1] == a[2] for c in C if b[3] == c[1] for d in D if d[2] == c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((a[0] - b[0]) * (c[3] + d[1])
            for a in A for b in B if b[1] == a[2]
            for c in C if b[3] == c[1] for d in D if d[2] == c[0]),
    )

    A = ((0, -1, 0, 0), (0, -1, 0, 0), (0, 1, 0, 0), (0, 2, 0, 0))
    B = ((0, 1, 2, 0), (0, 1, -3, 0), (0, 2, 1, 0))
    C = ((0, 1, 0, 0), (0, 2, 0, 0), (0, 2, 0, 0), (0, 3, 0, 0))
    D = ((0, 1, 8, 0), (0, 2, 3, 0), (0, 3, 1, 0), (0, 3, -2, 0))
    yield (
        "cutoffs",
        "sum((c[1] - a[1]) * (d[2] + b[2]) for a in A for b in B if a[1] < b[1] for c in C if c[1] >= b[1] for d in D if c[1] < d[1])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((c[1] - a[1]) * (d[2] + b[2])
            for a in A for b in B if a[1] < b[1]
            for c in C if c[1] >= b[1] for d in D if c[1] < d[1]),
    )

    A = ((1, 0, 2, 0), (1, 0, -1, 0), (2, 0, 3, 0))
    B = ((1, 4, 0, 0), (1, -2, 0, 0), (2, -1, 0, 0))
    C = ((1, 3, 0, 0), (2, 1, 0, 0), (2, -2, 0, 0), (3, 7, 0, 0))
    D = ((1, 2, 0, 0), (1, -1, 0, 0), (2, 3, 0, 0))
    E = ((1, 0, 1, 0), (-3, 0, 1, 0), (5, 0, 2, 0))
    yield (
        "fanout",
        "sum(a[2] * b[1] - c[1] * d[1] + e[0] for a in A for b in B if b[0] == a[0] for c in C if c[0] != b[0] for d in D if b[0] == d[0] for e in E if e[2] == c[0])",
        {"A": A, "B": B, "C": C, "D": D, "E": E},
        sum(a[2] * b[1] - c[1] * d[1] + e[0]
            for a in A for b in B if b[0] == a[0]
            for c in C if c[0] != b[0] for d in D if b[0] == d[0]
            for e in E if e[2] == c[0]),
    )

    A = ((0, 2, 4, 8), (1, 2, 4, 8)) * 2
    B = ((7, 1, 4, 6), (3, 0, 5, 8))
    C = ((4, 5, 0, 9), (4, 5, 1, 9)) * 2
    D = ((8, 7, 6, 1), (3, 2, 4, 0))
    E = ((1, 4, 9, 2), (0, 4, 9, 2))
    F = ((7, 1, 3, 5), (8, 0, 2, 5)) * 2
    G = ((3, 3, 0, 3), (2, 2, 1, 2))
    H = ((6, 2, 4, 1), (7, 2, 4, 0))
    yield (
        "stair",
        "sum(-7 for a in A for b in B if a[0] <= b[1] for c in C if c[2] >= b[1] for d in D if c[2] <= d[3] for e in E if e[0] >= d[3] for f in F if f[1] >= e[0] for g in G if f[1] <= g[2] for h in H if g[2] <= h[3])",
        {"A": A, "B": B, "C": C, "D": D, "E": E, "F": F, "G": G, "H": H},
        sum(-7 for a in A for b in B if a[0] <= b[1] for c in C if c[2] >= b[1]
            for d in D if c[2] <= d[3] for e in E if e[0] >= d[3]
            for f in F if f[1] >= e[0] for g in G if f[1] <= g[2]
            for h in H if g[2] <= h[3]),
    )

    A = ((1, 3, 0, 0), (1, -1, 0, 0), (2, 4, 0, 0))
    B = ((1, 0, 0, 1), (2, 0, 0, 3))
    C = ((1, 1, 0, 0), (2, 2, 0, 0))
    D = ((1, 0, 0, -2), (1, 0, 0, 1), (2, 0, 0, 4))
    E = ((1, 0, 2, 0), (1, 0, -2, 0), (2, 0, 3, 0))
    F = ((1, 0, 3, 0), (2, 0, 2, 0), (2, 0, 5, 0))
    yield (
        "detour",
        "sum((a[1] + c[1]) * (e[2] - f[2]) + b[3] * d[3] for a in A for b in B if b[0] == a[0] for c in C for d in D if c[0] == d[0] for e in E if e[0] == b[0] for f in F if d[0] == f[0])",
        {"A": A, "B": B, "C": C, "D": D, "E": E, "F": F},
        sum((a[1] + c[1]) * (e[2] - f[2]) + b[3] * d[3]
            for a in A for b in B if b[0] == a[0]
            for c in C for d in D if c[0] == d[0]
            for e in E if e[0] == b[0] for f in F if d[0] == f[0]),
    )

    A = ((5, 1000000, 1, 0), (5, 1000000, 1, 0), (8, -2, 2, 0))
    B = ((1, 1000000, 4, 0), (1, -1000000, 4, 0), (1, 3, 4, 1))
    C = ((0, 2, 0, 0), (0, -3, 0, 0), (1, -4, 0, 0))
    D = ((0, 7, 0, 0), (1, 1000000, 0, 0))
    yield (
        "offset",
        "sum(a[1] * (b[1] * b[1] + c[1]) * d[1] for a in A for b in B if a[2] > b[3] for c in C if c[0] == b[3] for d in D if d[0] != c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(a[1] * (b[1] * b[1] + c[1]) * d[1]
            for a in A for b in B if a[2] > b[3]
            for c in C if c[0] == b[3] for d in D if d[0] != c[0]),
    )

    A = ((1, 0, 0, 2), (1, 0, 0, 3))
    B = ((1, 5, 0, 0), (1, 5, 0, 0), (2, 1, 0, 0))
    C = ((1, 3, 0, 0), (2, -1, 0, 0), (2, -1, 0, 0))
    D = ((2, 0, 4, 0), (2, 0, 7, 0))
    yield (
        "broken",
        "sum(17 + a[3] * d[2] - b[1] * c[1] for a in A for b in B if b[0] == a[0] for c in C if b[0] == c[0] for d in D if c[0] == d[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(17 + a[3] * d[2] - b[1] * c[1]
            for a in A for b in B if b[0] == a[0]
            for c in C if b[0] == c[0] for d in D if c[0] == d[0]),
    )

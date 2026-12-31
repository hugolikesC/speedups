"""Eight short sums over chains of four tables."""


def cases():
    A = ((2, 3, 0, 0), (2, 3, 0, 0), (-1, 4, 0, 0))
    B = ((2, 7, 0, 0), (2, 7, 0, 0), (2, 8, 0, 0), (-1, 7, 0, 0))
    C = ((7, 3, 0, 0), (7, 4, 0, 0), (8, 3, 0, 0))
    D = ((3, 0, 0, 0), (3, 0, 0, 0), (4, 0, 0, 0))
    yield (
        "ties",
        "sum(1 for a in A for b in B if b[0] == a[0] for c in C if b[1] == c[0] for d in D if d[0] == c[1])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(1 for a in A for b in B if b[0] == a[0]
            for c in C if b[1] == c[0] for d in D if d[0] == c[1]),
    )

    A = ((-1, 0, 0, 0), (0, 0, 0, 0), (1, 0, 0, 0))
    B = ((0, 1, 0, 0), (1, 1, 0, 0), (-1, 1, 0, 0))
    C = ((1, 2, 0, 0), (0, 2, 0, 0), (-1, 2, 0, 0))
    D = ((0, 3, 0, 0), (-1, 3, 0, 0), (1, 3, 0, 0))
    yield (
        "stairs",
        "sum(d[0] - a[0] for a in A for b in B if b[0] >= a[0] for c in C if b[0] <= c[0] for d in D if d[0] >= c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(d[0] - a[0] for a in A for b in B if b[0] >= a[0]
            for c in C if b[0] <= c[0] for d in D if d[0] >= c[0]),
    )

    A = ((-1, -2, 4, 0), (2, 3, 1, 0), (0, 1, -3, 0))
    B = ((2, 4, -2, 0), (0, -1, 5, 0), (2, 1, 2, 0))
    C = ((-1, 3, 2, 0), (0, 5, -1, 0), (2, -2, 6, 0))
    D = ((0, 4, -3, 0), (1, -1, 0, 0), (-1, 6, 2, 0))
    yield (
        "turns",
        "sum(a[1] * b[1] - c[1] * d[1] + (a[2] - d[2]) * (c[2] + b[2]) for a in A for b in B if a[0] < b[0] for c in C if c[0] < b[0] for d in D if d[0] > c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(a[1] * b[1] - c[1] * d[1] + (a[2] - d[2]) * (c[2] + b[2])
            for a in A for b in B if a[0] < b[0]
            for c in C if c[0] < b[0] for d in D if d[0] > c[0]),
    )

    A = ((0, 3, 0, 1), (0, -2, 0, 1), (0, 1, 0, -1))
    B = ((1, 5, 2, 0), (-1, 3, 1, 0), (1, 5, 2, 0))
    C = ((2, -3, 0, 1), (1, 4, 0, -1), (2, 2, 0, 0))
    D = ((1, -6, 0, 0), (-1, 2, 0, 0), (0, 3, 0, 0))
    yield (
        "exclusions",
        "sum((-2 * a[1] + d[1]) * (b[1] - c[1]) for a in A for b in B if b[0] != a[3] for c in C if c[0] != b[2] for d in D if c[3] != d[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((-2 * a[1] + d[1]) * (b[1] - c[1])
            for a in A for b in B if b[0] != a[3]
            for c in C if c[0] != b[2] for d in D if c[3] != d[0]),
    )

    A = ((0, 3, 0, -8), (0, 1, 0, 2))
    B = ((0, 2, 1, 0), (0, -1, 3, 0))
    C = ()
    D = ((0, -2, 5, 0), (0, 2, 4, 0))
    yield (
        "vacant",
        "sum((a[3] + 5) * d[2] - 9 for a in A for b in B if b[1] <= a[1] for c in C if c[1] == b[2] for d in D if d[1] != c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((a[3] + 5) * d[2] - 9 for a in A for b in B if b[1] <= a[1]
            for c in C if c[1] == b[2] for d in D if d[1] != c[0]),
    )

    A = ((3, 1, 0, 0), (3, -1, 0, 0))
    B = ((3, 4, 0, 0), (9, 7, 0, 0))
    C = ((4, 8, 0, 0), (7, 10, 0, 0))
    D = ((9, 0, 0, 1), (10, 0, 0, 3))
    yield (
        "split",
        "sum(7 + 2 * c[1] - d[3] for a in A for b in B if a[0] == b[0] for c in C if c[0] == b[1] for d in D if c[1] >= d[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(7 + 2 * c[1] - d[3] for a in A for b in B if a[0] == b[0]
            for c in C if c[0] == b[1] for d in D if c[1] >= d[0]),
    )

    A = ((1, 1000000, 0, 0), (-1, -1000000, 0, 0))
    B = ((1, -1000000, 10, 0),)
    C = ((10, 1000000, 0, 0),)
    D = ((9, 1000000, 0, 0), (10, -1000000, 0, 0))
    yield (
        "wide",
        "sum(a[1] * a[1] * b[1] * c[1] * d[1] - 1000000 for a in A for b in B if b[0] >= a[0] for c in C if c[0] == b[2] for d in D if d[0] < c[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum(a[1] * a[1] * b[1] * c[1] * d[1] - 1000000
            for a in A for b in B if b[0] >= a[0]
            for c in C if c[0] == b[2] for d in D if d[0] < c[0]),
    )

    A = ((0, -3, 2, 0), (0, 1, 4, 0), (0, -1, 1, 0), (0, 2, 0, 0)) * 2
    B = ((0, 3, 0, 0), (1, -2, 1, 0), (2, 5, 1, 0), (4, -5, 3, 0)) * 2
    C = ((3, 4, 1, 0), (1, -3, 2, 0), (0, -5, 3, 0), (3, 1, 0, 0)) * 2
    D = ((0, 2, 0, 0), (1, -2, 0, 0), (2, 4, 0, 0), (-1, 6, 0, 0))
    yield (
        "expansion",
        "sum((a[1] + 1) * (a[1] - 1) * (b[1] + 2) * (b[1] - 2) * (c[1] + 3) * (d[1] - 4) for a in A for b in B if a[2] >= b[0] for c in C if b[2] != c[0] for d in D if c[2] > d[0])",
        {"A": A, "B": B, "C": C, "D": D},
        sum((a[1] + 1) * (a[1] - 1) * (b[1] + 2) * (b[1] - 2)
            * (c[1] + 3) * (d[1] - 4) for a in A for b in B if a[2] >= b[0]
            for c in C if b[2] != c[0] for d in D if c[2] > d[0]),
    )

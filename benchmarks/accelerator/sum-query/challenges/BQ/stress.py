"""Eight small integer sums that distinguish the first and last fields."""


def cases():
    lots = ((2, 91, -34, 7), (-1, 13, 6, 2), (2, 91, -34, 7),
            (7, 44, 0, -1), (0, 5, -9, 2))
    quotes = ((7, 3, 8, 2), (2, 9, 1, -1), (-1, 6, 12, 2),
              (4, -12, 11, 7), (2, 31, 8, 0))
    yield (
        "front",
        "sum(lot[3] * quote[0] for lot in lots for quote in quotes if lot[0] == quote[3])",
        {"lots": lots, "quotes": quotes},
        sum(lot[3] * quote[0] for lot in lots for quote in quotes if lot[0] == quote[3]),
    )
    yield (
        "back",
        "sum(lot[0] * quote[3] for lot in lots for quote in quotes if lot[3] == quote[0])",
        {"quotes": quotes, "lots": lots},
        sum(lot[0] * quote[3] for lot in lots for quote in quotes if lot[3] == quote[0]),
    )

    # Reverse the join direction and independently permute both tables.
    asks = ((7, 5, -2, -1), (-8, -1, 14, 3), (2, 3, 5, 0),
            (7, 5, -2, -1), (10, 2, 0, 5))
    bids = ((3, 5, 1, -2), (-1, 0, -4, 9), (5, 6, 7, 6),
            (0, 8, -9, 1), (3, 5, 1, 7))
    yield (
        "rising",
        "sum((bid[3] - ask[0]) * (bid[0] - ask[3] + 1) for ask in asks for bid in bids if ask[3] < bid[0])",
        {"asks": asks, "bids": bids},
        sum((bid[3] - ask[0]) * (bid[0] - ask[3] + 1)
            for ask in asks for bid in bids if ask[3] < bid[0]),
    )
    asks = asks[::-1]
    bids = bids[2:] + bids[:2]
    yield (
        "falling",
        "sum((bid[3] - ask[0]) * (bid[0] - ask[3] + 1) for bid in bids for ask in asks if bid[0] > ask[3])",
        {"asks": asks, "bids": bids},
        sum((bid[3] - ask[0]) * (bid[0] - ask[3] + 1)
            for bid in bids for ask in asks if bid[0] > ask[3]),
    )

    # The two cutoffs must refer to the same pivot row.
    pivots = ((2, 33, -19, 1), (-1, 42, -7, 3), (3, 8, 1, -2))
    west = ((-2, 14, -2, 4), (1, 7, 5, 5), (3, 5, -3, -1), (1, 7, 5, 2))
    east = ((2, 8, 1, 3), (-1, 2, -6, 1), (6, 3, 2, -1), (5, 5, 1, 2))
    yield (
        "paired",
        "sum((p[0] * u[3] - p[3] * v[0]) * (u[0] + v[3]) for p in pivots for u in west if u[0] <= p[3] for v in east if v[3] >= p[0])",
        {"east": east, "pivots": pivots, "west": west},
        sum((p[0] * u[3] - p[3] * v[0]) * (u[0] + v[3])
            for p in pivots for u in west if u[0] <= p[3] for v in east if v[3] >= p[0]),
    )
    pivots = ((2, 33, -19, 3), (-1, 42, -7, -2), (3, 8, 1, 1))
    yield (
        "crossed",
        "sum((p[0] * u[3] - p[3] * v[0]) * (u[0] + v[3]) for p in pivots for v in east if p[0] <= v[3] for u in west if p[3] >= u[0])",
        {"west": west, "pivots": pivots, "east": east},
        sum((p[0] * u[3] - p[3] * v[0]) * (u[0] + v[3])
            for p in pivots for v in east if p[0] <= v[3] for u in west if p[3] >= u[0]),
    )

    invoices = ((1_000_000, -2, 3, 4), (1, 9, 3, 0), (-1_000_000, 3, 3, 4))
    rates = ((0, 3, 5, 1_000_000), (4, 2, -1, 3), (-1, 5, -9, -2))
    yield (
        "residual",
        "sum(a[0] * a[0] * a[0] * b[3] + a[3] for a in invoices for b in rates if b[0] != a[3])",
        {"rates": rates, "invoices": invoices},
        sum(a[0] * a[0] * a[0] * b[3] + a[3]
            for a in invoices for b in rates if b[0] != a[3]),
    )

    starts = ((2, 8, 1, 10), (-5, 3, 0, 20))
    forks = ((20, 8, 1, -7), (10, 1, 0, 9))
    rails = ((9, 3, -4, 1), (-7, -6, 0, 2))
    loops = ((2, 7, -3, 50), (1, 8, 2, 60))
    bridges = ((50, -4, 1, 4), (60, 5, 2, 3))
    bends = ((3, 8, 6, 34), (4, 7, -9, -6))
    links = ((-6, 2, 5, 40), (34, -8, 7, -11))
    ends = ((40, 1, 2, 7), (-11, 3, 4, 13), (-11, 3, 4, 13))
    yield (
        "relay",
        "sum(a[0] * h[3] + a[3] - h[0] for a in starts for b in forks if b[0] == a[3] for c in rails if c[0] == b[3] for d in loops if d[0] == c[3] for e in bridges if e[0] == d[3] for f in bends if f[0] == e[3] for g in links if g[0] == f[3] for h in ends if h[0] == g[3])",
        {"ends": ends, "links": links, "bends": bends, "bridges": bridges,
         "loops": loops, "rails": rails, "forks": forks, "starts": starts},
        sum(a[0] * h[3] + a[3] - h[0] for a in starts
            for b in forks if b[0] == a[3] for c in rails if c[0] == b[3]
            for d in loops if d[0] == c[3] for e in bridges if e[0] == d[3]
            for f in bends if f[0] == e[3] for g in links if g[0] == f[3]
            for h in ends if h[0] == g[3]),
    )

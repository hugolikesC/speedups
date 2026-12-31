"""Small exact analytics queries with repeated factors."""


def cases():
    # Subtract before taking sixth powers. The signed errors are
    # 1, -2, -3, 4, -2 and 0, even though both inputs can be large.
    residuals = (
        "sixth error moment",
        "sum((obs[1] - obs[2]) * (obs[1] - obs[2]) * (obs[1] - obs[2]) * (obs[1] - obs[2]) * (obs[1] - obs[2]) * (obs[1] - obs[2]) for obs in readings)",
        {"readings": ((1, 1000000, 999999, 0), (2, -1000000, -999998, 0),
                      (3, 999997, 1000000, 0), (4, -999996, -1000000, 0),
                      (2, -1000000, -999998, 0), (5, 1000000, 1000000, 0))},
        1 + 2 * 2**6 + 3**6 + 4**6,
    )

    # Equal and opposite group 2 errors cancel once per gain row.
    weighted = (
        "signed calibration",
        "sum(err[1] * err[1] * err[1] * err[1] * err[1] * err[1] * err[1] * gain[1] * gain[1] for err in deviations for gain in gains if gain[0] == err[0])",
        {"deviations": ((2, -1000000, 1, 0), (3, -3, 1, 0),
                        (2, 1000000, 1, 0), (7, 999999, 1, 0)),
         "gains": ((3, 4, 0, 0), (2, -1000000, 0, 0), (3, -4, 0, 0),
                   (2, -1000000, 0, 0))},
        -(3**7) * 32,
    )

    # Only the first window precedes the reading at position 2.
    minimum = (
        "ninth moment minimum",
        "sum(drift[2] * drift[2] * drift[2] * drift[2] * drift[2] * drift[2] * drift[2] * drift[2] * drift[2] for drift in offsets for gate in windows if gate[0] < drift[0])",
        {"offsets": ((2, 7, -128, 0), (1, 8, 1000000, 0)),
         "windows": ((1, 0, 0, 0), (2, 1, 0, 0), (3, 2, 0, 0))},
        -(2**63),
    )

    # Two physical parcels paired with four other lanes give eight
    # copies of a sixth power equal to 2^60.
    excess = (
        "duplicate parcel loads",
        "sum(parcel[1] * parcel[1] * parcel[1] * parcel[1] * parcel[1] * parcel[1] for parcel in parcels for route in lanes if route[0] != parcel[0])",
        {"parcels": ((5, -1024, 0, 0), (5, -1024, 0, 0)),
         "lanes": ((5, 0, 0, 0), (4, 0, 0, 0), (6, 0, 0, 0),
                   (4, 0, 0, 0), (7, 0, 0, 0))},
        2**63,
    )

    # Strict lateness thresholds exclude the charge at 20. Matching
    # shifts supply five units, and the negative adjustment stays signed.
    penalties = (
        "delay adjustment",
        "sum(-2 * miss[2] * miss[2] * miss[2] * miss[2] * tier[1] * tier[1] * tier[1] * shift[2] for miss in delays for tier in charges if miss[1] > tier[0] for shift in shifts if shift[1] == miss[0])",
        {"delays": ((8, 20, -1000000, 1), (9, 18, 1000000, 0)),
         "charges": ((19, 1000, 0, 0), (20, 1000000, 0, 0),
                     (18, -100, 0, 0), (19, 1000, 0, 0)),
         "shifts": ((1, 8, 3, 0), (2, 8, 2, 0), (3, 9, 7, 0))},
        -2 * 10**24 * (2 * 1000**3 - 100**3) * 5,
    )

    # Six independent swatch slots for each of eight colour families.
    # Two blue catalogues serve line 7. Line 8 has no red choices.
    palettes = (
        "forty-eight swatch slots",
        "sum((a[1] * a[1] * a[1] * a[1] * a[1] * a[1]) * (b[1] * b[1] * b[1] * b[1] * b[1] * b[1]) * (c[1] * c[1] * c[1] * c[1] * c[1] * c[1]) * (d[1] * d[1] * d[1] * d[1] * d[1] * d[1]) * (e[1] * e[1] * e[1] * e[1] * e[1] * e[1]) * (f[1] * f[1] * f[1] * f[1] * f[1] * f[1]) * (g[1] * g[1] * g[1] * g[1] * g[1] * g[1]) * (h[1] * h[1] * h[1] * h[1] * h[1] * h[1]) for a in red for b in blue if b[0] == a[0] for c in mint if c[0] == a[0] for d in ivory if d[0] == a[0] for e in gold if e[0] == a[0] for f in navy if f[0] == a[0] for g in coral if g[0] == a[0] for h in pearl if h[0] == a[0])",
        {"red": ((7, 2, 0, 0), (8, 0, 0, 0)),
         "blue": ((7, 3, 0, 0), (7, 3, 0, 0), (8, 9, 0, 0)),
         "mint": ((7, 4, 0, 0), (8, 10, 0, 0)),
         "ivory": ((7, 5, 0, 0), (8, 10, 0, 0)),
         "gold": ((7, 6, 0, 0), (8, 10, 0, 0)),
         "navy": ((7, 7, 0, 0), (8, 10, 0, 0)),
         "coral": ((7, 8, 0, 0), (8, 10, 0, 0)),
         "pearl": ((7, 9, 0, 0), (8, 10, 0, 0))},
        2 * 362880**6,
    )

    # Only the boundary pair at 4 qualifies. For consecutive integers,
    # x^4 - (x-1)^4 equals (2x-1) times the sum of their squares.
    quota = (
        "fourth power adjustment",
        "sum(stock[1] * stock[1] * stock[1] * stock[1] - goal[2] * goal[2] * goal[2] * goal[2] for stock in outputs for goal in targets if stock[0] <= goal[0] for copyrow in copies)",
        {"outputs": ((4, 1000000, 0, 0), (5, 500000, 0, 0)),
         "targets": ((4, 0, 999999, 0), (3, 0, 1, 0)),
         "copies": ((0, 0, 0, 0), (0, 0, 0, 0))},
        2 * 1999999 * (1000000**2 + 999999**2),
    )

    # No shipments were approved, even though the size comparison matches.
    unopened = (
        "empty release list",
        "sum(sheet[1] * sheet[1] * sheet[1] * sheet[1] * pack[2] * pack[2] * pack[2] * pack[2] for sheet in panels for pack in bundles if pack[1] >= sheet[1] for permit in approvals if permit[0] == pack[0])",
        {"panels": ((30, 1000000, 4, 1), (31, 999999, 2, 3)),
         "bundles": ((9, 1000000, 1000000, 1),), "approvals": ()},
        0,
    )
    return residuals, weighted, minimum, excess, penalties, palettes, quota, unopened

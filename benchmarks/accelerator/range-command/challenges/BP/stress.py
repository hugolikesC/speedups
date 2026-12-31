"""Affine quotes in cents over rectangular, ordered and dependent choices."""

from math import comb, prod


def _workshop():
    # Add the arithmetic progression of finish prices once per base model.
    total = 0
    for a in range(2):
        for b in range(1 + a):
            for c in range(1 + a + 2 * b):
                for d in range(1 + b + c):
                    count = 1 + a + 2 * b + 3 * c + 8 * d
                    first = 3000 + 91 * a + 37 * b - 19 * c + 12 * d
                    total += count * first + 3 * comb(count, 2)
    return total


def _returns():
    # Accumulate credits and two classes of deductions separately.
    credits = holding = handling = 0
    for returned in range(15):
        for purchased in range(returned):
            for grade in range(1 + returned + purchased):
                credits += 2100
                holding += (returned - purchased) * 99
                handling += 63 * grade
    return holding + handling - credits


def cases():
    n = 10**15
    linear = n * (n - 1) // 2
    square = n * (n - 1) * (2 * n - 1) // 6

    # A rectangular grid has average price halfway between opposite corners.
    sizes = (n, n - 3, 5, 6, 13)
    gradients = (1_000_000, 337, -39, 147, 8)
    corner_sum = 2 * 1999 + sum(g * (m - 1) for g, m in zip(gradients, sizes))

    return (
        ("delay-credit",
         "sum(-150 - extra * d for d in range(1000000000000000))",
         {"extra": 7}, -150 * n - 7 * linear),

        # Each row has 12+3*i seats. Its endpoint prices sum to 3645+23*i.
        ("seat-map",
         "sum(base + rise * i + aisle * j for i in range(1000000000000000) "
         "for j in range(12 + 3 * i))",
         {"base": 1850, "rise": 19, "aisle": -5},
         (12 * 3645 * n + (12 * 23 + 3 * 3645) * linear + 69 * square) // 2),

        # Five weakly ordered timestamps cut n-1 units into six exchangeable
        # gaps. Each gap sums to C(n+4,6) over all timestamp combinations.
        ("freight",
         "sum(start + depot * (a - b) + rail * (b - c) + port * (c - d) "
         "+ road * (d - e) + storage * e for a in range(1000000000000000) "
         "for b in range(1 + a) for c in range(1 + b) "
         "for d in range(1 + c) for e in range(1 + d))",
         {"start": 704, "depot": 11, "rail": 7, "port": 23, "road": 13, "storage": 5},
         704 * comb(n + 4, 5) + 59 * comb(n + 4, 6)),

        ("poster-grid",
         "sum(fixed + width * w + height * h + ink * c + finish * f + stock * s "
         "for w in range(1000000000000000) for h in range(999999999999997) "
         "for c in range(5) for f in range(6) for s in range(13))",
         {"fixed": 1999, "width": 1_000_000, "height": 337, "ink": -39,
          "finish": 147, "stock": 8},
         prod(sizes) * corner_sum // 2),

        # The zero third bound excludes every quote, including rush orders.
        ("closed-bay",
         "sum(base + distance * i + day * j - rebate * k + rush * t "
         "for i in range(9876543210) for j in range(1000000000000000) "
         "for k in range(0) for t in range(1 + 8 * i + 7 * j + k))",
         {"base": 99, "distance": 87, "day": 6, "rebate": 34, "rush": 3}, 0),

        # Lane w contributes (8*z+3*w)*(48+45*z-2*w) after summing s.
        ("zone-mail",
         "sum(base + zone * z - lane * w + slot * s for z in range(1000000000000000) "
         "for w in range(6) for s in range(8 * z + 3 * w))",
         {"base": 49, "zone": 37, "lane": 5, "slot": 2},
         2160 * square + 4089 * linear + 1830 * n),

        ("workshop",
         "sum(base + frame * a + panel * b + insert * c + shade * d + finish * e "
         "for a in range(2) for b in range(1 + a) for c in range(1 + a + 2 * b) "
         "for d in range(1 + b + c) for e in range(1 + a + 2 * b + 3 * c + 8 * d))",
         {"base": 3000, "frame": 91, "panel": 37, "insert": -19, "shade": 12, "finish": 3},
         _workshop()),

        ("returns",
         "sum(holding * (r - p) + handling * s - original for r in range(15) "
         "for p in range(r) for s in range(1 + r + p))",
         {"holding": 99, "handling": 63, "original": 2100}, _returns()),
    )

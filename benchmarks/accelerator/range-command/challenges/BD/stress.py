"""Fixed range sums with deliberately varied spacing and grouping."""


def _tiered_lots(margin):
    total = 0
    for a in range(3):
        for b in range(a + 2):
            scale = (a + 1) * (b + 2)
            for c in range(a + b + 1):
                for d in range(b + 1):
                    base = (a - b) * (c + 1) + margin - d
                    for e in range(c + d + 1):
                        total += scale * (e + 1) * (base + e)
    return total


def _lane_adjustment(unit):
    total = 0
    for u in range(2):
        for v in range(3):
            for w in range(2 * u + v + 1):
                factor = unit + u - v + w - 1
                for x in range(w + 1):
                    for y in range(8 * u + 2 * w + x):
                        total += factor * (4 + x - y)
    return total


def _paired_stock():
    total = 0
    for a in range(4):
        for b in range(a + 1):
            for c in range(2 * a + b + 2):
                for d in range(b + c + 1):
                    total += (a + b) * (c - d) - a * b + c * d + 9
    return total


def _nested_credits(fee):
    total = 0
    for i in range(5):
        for j in range(2 * i + 2):
            for k in range(i + j + 2):
                total += i + k + 1 - j - fee
    return total


def cases():
    n = 10**15
    return (
        (
            "odd-fee",
            "sum(  ( (unit) * ( 2*i + 1 ) ) - ( (fee) ) "
            "for i in range( 1000000000000000 )  )",
            {"unit": 13, "fee": 7},
            13 * n * n - 7 * n,
        ),
        (
            "batch-widths",
            "sum( cost * (r - (l - 1)) * ( (r + 1) - l ) + adjustment "
            "for r in range(1000000000000000) for l in range( r + 1 ) )",
            {"cost": 5, "adjustment": -3},
            5 * n * (n + 1)**2 * (n + 2) // 12 - 3 * n * (n + 1) // 2,
        ),
        (
            "empty-queue",
            "sum( ((credit - ( -3 )) * ( i+1 )) + (j*k) "
            "for i in range(7) for j in range(  0  ) for k in range(i + j + 2) )",
            {"credit": -9},
            0,
        ),
        (
            "tiered-lots",
            "sum( ((a - b) * (c + 1) - (d - (e + margin)))  * "
            "( ((a+1) * (b+2)) * (e + 1) ) for a in range(3) "
            "for b in range( a + 2 ) for c in range(b+a+1) "
            "for d in range(b + 1) for e in range( c + d + 1 ) )",
            {"margin": -2},
            _tiered_lots(-2),
        ),
        (
            "lane-adjustment",
            "sum(((unit+u) - (v - ( w - 1 ))) * ((x - (y + -4))) "
            "for u in range(2) for v in range( 3 ) for w in range( 2 * u + v + 1 ) "
            "for x in range(w+1) for y in range(8   * u + 2*w + x + 0))",
            {"unit": -6},
            _lane_adjustment(-6),
        ),
        (
            "paired-stock",
            "sum( ((a + b)*( c-d )) - (a*b - c*d) - -9 "
            "for a in range(4) for b in range(a + 1) "
            "for c in range(2*a + b + 2) for d in range( b + c + 1 ))",
            {},
            _paired_stock(),
        ),
        (
            "power-gap",
            "sum( ((i + 1)*(i+1)*(i+1)) * ((i+1) * (i+1) * (i+1)) "
            "* ((i+1)*(i+1)*(i + 1)) - ((i*i*i) * (i * i * i) * (i*i*i)) "
            "for i in range( 1000000000000 ) )",
            {},
            (10**12)**9,
        ),
        (
            "nested-credits",
            "sum(  ( i - ( j - ( k - ( fee - 1 ) ) ) )    "
            "for   i   in  range( 5 )   for j in range( 2 * i + 2 )   "
            "for k in range(  i + j  + 2 ) )",
            {"fee": 9},
            _nested_credits(9),
        ),
    )

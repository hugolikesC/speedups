"""Static integer sums sensitive to arithmetic grouping."""


def cases():
    bases = ((20, 1, 0, 0), (12, 2, 0, 0))
    fees = ((7, 1, 4, 0), (7, 1, 4, 0), (3, 2, 5, 0))
    rebates = ((2, 5, 0, 0), (-3, 4, 0, 0))
    yield (
        "left_chain",
        "sum(base[0] - fee[0] - rebate[0] for base in bases for fee in fees if fee[1] == base[1] for rebate in rebates if fee[2] != rebate[1])",
        {"bases": bases, "fees": fees, "rebates": rebates},
        sum(
            base[0] - fee[0] - rebate[0]
            for base in bases
            for fee in fees if fee[1] == base[1]
            for rebate in rebates if fee[2] != rebate[1]
        ),
    )
    yield (
        "right_chain",
        "sum(base[0] - (fee[0] - rebate[0]) for base in bases for fee in fees if fee[1] == base[1] for rebate in rebates if fee[2] != rebate[1])",
        {"bases": bases, "fees": fees, "rebates": rebates},
        sum(
            base[0] - (fee[0] - rebate[0])
            for base in bases
            for fee in fees if fee[1] == base[1]
            for rebate in rebates if fee[2] != rebate[1]
        ),
    )

    quotes = ((9, -2, 3, 1), (4, 5, -1, 2))
    steps = ((3, 2, 1, 0), (-2, -4, 2, 0))
    yield (
        "precedence",
        "sum(p[0] + p[1] * q[0] - q[1] * p[2] for p in quotes for q in steps if q[2] <= p[3])",
        {"quotes": quotes, "steps": steps},
        sum(
            p[0] + p[1] * q[0] - q[1] * p[2]
            for p in quotes for q in steps if q[2] <= p[3]
        ),
    )
    yield (
        "grouped",
        "sum((p[0] + p[1]) * (q[0] - q[1]) * p[2] for p in quotes for q in steps if p[3] >= q[2])",
        {"quotes": quotes, "steps": steps},
        sum(
            (p[0] + p[1]) * (q[0] - q[1]) * p[2]
            for p in quotes for q in steps if p[3] >= q[2]
        ),
    )

    lines = ((5, 2, 1, 0), (2, 6, -3, 1), (5, 2, 1, 0))
    yield (
        "signed",
        "sum((-3) * (line[0] - (line[1] - (-2))) - (4 - line[2] * (-5)) for line in lines)",
        {"lines": lines},
        sum(
            (-3) * (line[0] - (line[1] - (-2))) - (4 - line[2] * (-5))
            for line in lines
        ),
    )

    m = 1_000_000
    starts = ((m, m, 1, 0), (-m, m, 2, 0), (-m, m, 2, 0))
    ends = ((m, -m, 7, 0), (m, m, -3, 1), (-m, m, 5, 2))
    yield (
        "residual",
        "sum(x[0] * (y[0] * x[1]) * y[1] - (y[1] * (x[1] * y[0] * x[0]) - y[2]) for x in starts for y in ends if x[2] > y[3])",
        {"starts": starts, "ends": ends},
        sum(
            x[0] * (y[0] * x[1]) * y[1] - (y[1] * (x[1] * y[0] * x[0]) - y[2])
            for x in starts for y in ends if x[2] > y[3]
        ),
    )

    factors = ((1, 4, -2, 3), (1, 4, -2, 3), (-1, 9, 3, 7),
               (999999, -999998, 999997, -999996))
    scales = ((999995, -999994, 4, 0), (-5, 0, 9, 0))
    yield (
        "expanded",
        "sum(((u[0] + 1) * (u[1] - 2)) * ((u[2] + 3) * (u[3] - 4)) * ((v[0] + 5) * (v[1] - 6)) for u in factors for v in scales if u[3] < v[2])",
        {"factors": factors, "scales": scales},
        sum(
            ((u[0] + 1) * (u[1] - 2)) * ((u[2] + 3) * (u[3] - 4))
            * ((v[0] + 5) * (v[1] - 6))
            for u in factors for v in scales if u[3] < v[2]
        ),
    )

    rates = ((1, 0, 0, 0), (2, 0, 0, 0))
    zones = ((1, 3, 0, 0), (2, 4, 0, 0))
    bands = ((8, 0, 0, 0),)
    levels = ((9, 0, 0, 0),)
    periods = ((3, 0, 0, 0), (3, 0, 0, 0))
    tags = ((6, 0, 0, 0),)
    blocks = ((6, 7, 0, 0),)
    lots = ()
    yield (
        "empty_tail",
        "sum(17 - (3 - 8) * (2 - (-4)) for rate in rates for zone in zones if rate[0] == zone[0] for band in bands for level in levels if band[0] < level[0] for period in periods for tag in tags for block in blocks if block[0] == tag[0] for lot in lots)",
        {"rates": rates, "zones": zones, "bands": bands, "levels": levels,
         "periods": periods, "tags": tags, "blocks": blocks, "lots": lots},
        sum(
            17 - (3 - 8) * (2 - (-4))
            for rate in rates for zone in zones if rate[0] == zone[0]
            for band in bands for level in levels if band[0] < level[0]
            for period in periods for tag in tags
            for block in blocks if block[0] == tag[0]
            for lot in lots
        ),
    )

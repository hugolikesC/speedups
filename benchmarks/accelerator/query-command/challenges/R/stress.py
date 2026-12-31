"""Synthetic threshold queries with exact hand-counted answers."""


def cases():
    m = 1000000
    p = 32768
    return [
        (
            "closing adjustments",
            "sum(close[1] * move[1] * move[2] * move[3] for close in closes "
            "for move in moves if move[0] <= close[0])",
            {
                "closes": ((2, 1, 0, 0), (0, 1, 0, 0), (-1, 9, 0, 0),
                           (1, -1, 0, 0), (2, 2, 0, 0)),
                "moves": ((2, -m, m, m), (0, m, m, m)) * 12 + ((1, 7, 1, 1),),
            },
            # Prefixes at days 0, 1 and 2 are L, L+7 and 7 with L = 12*m³.
            # The closing weights give L - (L+7) + 3*7.
            14,
        ),
        (
            "spare capacity",
            "sum(load[1] * load[2] * bay[3] for load in loads "
            "for bay in bays if load[0] < bay[0])",
            {
                "loads": ((10, 524288, 262144, 0), (9, 524288, 262144, 0)) * 8,
                "bays": ((11, 0, 0, 262144),) * 12 + ((9, 0, 0, 262144),) * 5
                        + ((10, 0, 0, 262144),) * 8,
            },
            # Loads at 10 have 12 eligible bays and loads at 9 have 20.
            # This gives 256 copies of 2**55, just beyond signed int64.
            2**63,
        ),
        (
            "inclusive refunds",
            "sum(cap[1] * cap[2] * refund[1] * refund[2] for cap in caps "
            "for refund in refunds if cap[0] >= refund[0])",
            {
                "caps": ((10, p, p, 0), (5, p, p, 0), (10, p, p, 0)),
                "refunds": ((5, -p, p, 0), (10, -p, p, 0), (5, -p, p, 0)),
            },
            # 3+2+3 negative products of magnitude 2**60.
            -(2**63),
        ),
        (
            "late fees",
            "sum(-1 * invoice[1] * invoice[2] * rate[1] * rate[2] - rate[3] "
            "for invoice in invoices for rate in rates if invoice[0] > rate[0])",
            {
                "invoices": ((1, p, p, 0),) * 3 + ((2, p, p, 0),),
                "rates": ((1, p, p, 1), (0, p, p, 0), (2, p, p, 5))
                         + ((1, p, p, 0),) * 3,
            },
            # 1+1+1+5 charges. Only the last invoice pays a one-unit supplement.
            -(2**63) - 1,
        ),
        (
            "nested rebates",
            "sum((ticket[1] * rebate[1] * rebate[2] + ticket[2]) * review[1] "
            "for review in reviews for ticket in tickets if review[0] >= ticket[0] "
            "for rebate in rebates if rebate[0] <= ticket[0])",
            {
                "reviews": ((2, m, 0, 0), (0, m, 0, 0), (1, -m, 0, 0), (2, m, 0, 0)),
                "tickets": ((2, -m, 3, 0), (1, m, 2, 0), (0, m, 1, 0),
                            (2, -m, 3, 0), (1, m, 2, 0)),
                "rebates": ((1, -m, m, 0), (0, m, m, 0)) * 2 + ((2, m, m, 0),),
            },
            # Day totals are 2*m³+2, 16 and -2*m³+30. Each day-2 review
            # sees 48. Subtracting day 1's prefix from day 0's gives -16.
            80 * m,
        ),
        (
            "split price variance",
            "sum((before[1] - after[1]) * (before[1] - after[1]) * pivot[1] * pivot[2] "
            "for pivot in pivots for before in opening if before[0] < pivot[0] "
            "for after in closing if pivot[0] <= after[0])",
            {
                "pivots": tuple((k, m, m, 0) for k in (3, 1, 2, 0, 1)),
                "opening": ((0, m, 0, 0), (2, m-2, 0, 0), (1, m-1, 0, 0), (0, m, 0, 0)),
                "closing": ((2, m-2, 0, 0), (1, m-1, 0, 0)) * 2 + ((0, m, 0, 0),),
            },
            # Each pivot at 1 has squared differences summing to 20.
            # At 2 they sum to 18. End pivots have one empty side.
            58 * m**2,
        ),
        (
            "unposted reversals",
            "sum(entry[1] * entry[2] * entry[3] for marker in markers "
            "for entry in entries if marker[0] > entry[0])",
            {
                "markers": tuple((k, 0, 0, 0) for k in (m, -m, 0, m-1, 0, m)),
                "entries": ((m, m, m, m), (-m, -m, m, m)) * 128,
            },
            # The whole ledger sums to zero. Five cutoffs see the early
            # debits, and neither cutoff at the maximum admits its reversals.
            -5 * 128 * m**3,
        ),
        (
            "missing approvals",
            "sum(crate[1] * crate[2] * quote[1] * quote[2] for crate in crates "
            "for quote in quotes if quote[0] <= crate[0] "
            "for approval in approvals if quote[0] < approval[0])",
            {
                "crates": ((4, m, m, 0),) * 3,
                "quotes": ((4, m, m, 0), (3, m, m, 0)) * 3,
                "approvals": (),
            },
            # The unreferenced last row is still required by every triple.
            0,
        ),
    ]

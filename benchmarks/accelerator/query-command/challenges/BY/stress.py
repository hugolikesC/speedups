"""Signed totals for synthetic reports excluding matching group codes."""


def _counts(level):
    # Recorded minus planned units differ by one in opposite directions.
    return (
        (0, level, level - 1, 1),
        (1, level - 1, level, 2),
        (0, level, level - 1, 3),
        (1, level - 1, level, 4),
    )


def cases():
    million = 1000000

    # Each reversed posting has the same conversion choices. Only the
    # one-unit adjustment remains, and it sees just the negative rate.
    reversals = (
        "reversal-remnant",
        "sum(post[1] * post[2] * post[3] * fx[1] for post in postings "
        "for fx in conversions if fx[0] != post[0])",
        {
            "postings": (
                (11, million, million, million),
                (11, -million, million, million),
            ) * 6 + ((-4, 1, 1, 1),),
            "conversions": ((-4, million, 0, 0), (-4, -999999, 0, 0), (11, -1, 0, 0)),
        },
        -1,
    )

    # Each lot contributes +/-5*10^18. Omitting the loss leaves two
    # positive lots. The two other offices each see a cancelling pair.
    omitted = (
        "omitted-loss",
        "sum(site[1] * lot[1] * lot[2] * lot[3] * 10 for site in offices "
        "for lot in lots if site[0] != lot[0])",
        {
            "offices": ((2, 1, 0, 0), (1, -1, 0, 0), (3, 1, 0, 0)),
            "lots": (
                (1, 500000, million, million),
                (2, -500000, million, million),
                (3, 500000, million, million),
            ),
        },
        10**19,
    )

    # Four negative and two positive matches of magnitude 2^62.
    minimum = (
        "minimum-rollup",
        "sum(invoice[1] * invoice[2] * scale[1] * scale[2] for invoice in invoices "
        "for scale in scales if scale[0] != invoice[0])",
        {
            "invoices": ((0, -32768, 65536, 0), (7, 32768, 65536, 0)) * 2,
            "scales": ((7, 32768, 65536, 0), (0, 32768, 65536, 0), (7, 32768, 65536, 0)),
        },
        -(2**63),
    )

    # The two transfers from group 2 are reversals. The remaining
    # transfer earns 2^15 * (2^16)^3 and pays a one-unit fee.
    maximum = (
        "upper-end-fee",
        "sum((move[1] - move[2]) * rate[1] * rate[2] * rate[3] - move[3] "
        "for move in transfers for rate in tariffs if move[0] != rate[0])",
        {
            "transfers": ((1, 65536, 32768, 1), (2, 32768, 65536, 0), (2, 65536, 32768, 0)),
            "tariffs": ((2, 65536, 65536, 65536), (1, million, million, million)),
        },
        2**63 - 1,
    )

    # The second step admits no fee. Only the first line with the first
    # step and the fee strictly below zero survives.
    below = (
        "one-below-minimum",
        "sum(-1 * line[1] * line[2] * line[3] * step[1] - fee[1] for line in lines "
        "for step in steps if line[0] != step[0] for fee in surcharges if fee[0] < step[2])",
        {
            "lines": ((1, 32768, 65536, 65536), (2, -32768, 65536, 65536)),
            "steps": ((2, 65536, 0, 0), (1, 65536, -1, 0)),
            "surcharges": ((-1, 1, 0, 0), (0, -1, 0, 0), (0, -1, 0, 0), (1, 1, 0, 0)),
        },
        -(2**63) - 1,
    )

    # For each store the two eligible lists have identical squared values
    # as multisets. Only the unit adjustment remains for each cross pair.
    audits = (
        "paired-audits",
        "sum(store[1] * band[1] * ((sale[1] * sale[1] - audit[1] * audit[1]) * band[2] + 1) "
        "for store in stores for sale in sales if sale[0] != store[0] "
        "for audit in reports if store[0] != audit[0] for band in bands if band[0] > store[2])",
        {
            "stores": ((-1, 1, 0, 0), (0, -1, 1, 0), (1, 1, 2, 0)),
            "sales": ((-1, million, 0, 0), (0, -1, 0, 0), (0, 2, 0, 0), (1, -999999, 0, 0)),
            "reports": ((1, 999999, 0, 0), (0, -2, 0, 0), (-1, -million, 0, 0), (0, 1, 0, 0)),
            "bands": (
                (0, 999999, million, 0),
                (1, million, million, 0),
                (2, -999999, million, 0),
                (2, million, million, 0),
                (3, -million, million, 0),
            ),
        },
        9 * 1 - 4 * (-999999) + 9 * (-million),
    )

    # Adjacent stages must alternate codes. Each of the two code sequences
    # gives 2^8 paths with three negative differences and one negative weight.
    chain = (
        "packing-variances",
        "sum((unit[1] - unit[2]) * (pack[1] - pack[2]) * (crate[1] - crate[2]) "
        "* (pallet[1] - pallet[2]) * (load[1] - load[2]) * (route[1] - route[2]) "
        "* leg[1] * zone[1] for unit in units for pack in packs if unit[0] != pack[0] "
        "for crate in crates if crate[0] != pack[0] for pallet in pallets if pallet[0] != crate[0] "
        "for load in loads if load[0] != pallet[0] for route in routes if route[0] != load[0] "
        "for leg in legs if leg[0] != route[0] for zone in zones if zone[0] != leg[0])",
        {
            "units": _counts(million),
            "packs": _counts(975000),
            "crates": _counts(900000),
            "pallets": _counts(850000),
            "loads": _counts(800000),
            "routes": _counts(700000),
            "legs": ((0, 3, 0, 0), (1, -3, 0, 0)) * 2,
            "zones": ((0, 5, 0, 0), (1, -5, 0, 0)) * 2,
        },
        2 * 2**8 * 15,
    )

    # No approvals means no contribution even though partial products
    # from the first two tables could exceed signed machine arithmetic.
    empty = (
        "awaiting-approval",
        "sum((ticket[1] - memo[1]) * ticket[2] * memo[2] * ticket[3] * grant[1] "
        "for ticket in requests for memo in corrections if memo[0] != ticket[0] "
        "for grant in approvals if grant[0] != ticket[0])",
        {
            "requests": ((6, million, million, million), (6, -million, million, million)),
            "corrections": ((7, -million, million, 0), (7, million, million, 0)),
            "approvals": (),
        },
        0,
    )
    return reversals, omitted, minimum, maximum, below, audits, chain, empty

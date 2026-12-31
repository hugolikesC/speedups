"""Small synthetic tables with large exact totals and partial sums."""


def cases():
    m = 1000000
    s = 524288
    # A product of three sides of length s contributes 2**57.
    limit = 2**63
    return (
        (
            "stock reversals",
            "sum(lot[0] * lot[1] * lot[2] * lot[3] for lot in turnovers)",
            {"turnovers": ((1, m, m, m),) * 32 + ((-1, m, m, m),) * 32
             + ((1, 3, 5, 7),)},
            105,
        ),
        (
            "regional ceiling",
            "sum(region[1] * block[1] * block[2] * block[3] for region in regions "
            "for block in blocks if block[0] == region[0])",
            {
                "regions": ((12, 1, 0, 0), (11, -1, 0, 0), (10, -1, 0, 0)),
                "blocks": ((12, s, s, s),) * 140 + ((11, s, s, s),) * 76
                + ((10, 1, 1, 1), (0, m, m, m)),
            },
            limit - 1,
        ),
        (
            "strict cutoff",
            "sum(sample[1] * sample[2] * sample[3] for cap in caps "
            "for sample in readings if sample[0] < cap[0])",
            {
                "caps": ((0, 0, 0, 0), (-3, 0, 0, 0)),
                "readings": ((-3, -s, s, s),) * 150 + ((-2, s, s, s),) * 86
                + ((0, m, m, m), (1, -m, m, m)),
            },
            -limit,
        ),
        (
            "excluded depots",
            "sum(move[1] * move[2] * move[3] for ban in exclusions "
            "for move in transfers if ban[0] != move[0])",
            {
                "exclusions": ((30, 0, 0, 0), (29, 0, 0, 0)),
                "transfers": ((30, m, m, m),) * 40 + ((29, -m, m, m),) * 40
                + ((29, -s, s, s),) * 64 + ((29, -1, 1, 1),),
            },
            -limit - 1,
        ),
        (
            "tile schedule",
            "sum(tile[1] * tile[2] * task[3] for tile in tiles for task in tasks)",
            {
                "tiles": ((2, s, s, 0),) * 20 + ((2, -s, s, 0),) * 12,
                "tasks": ((0, 0, 0, s),) * 8,
            },
            limit,
        ),
        (
            "matched corrections",
            "sum(receipt[1] * receipt[2] * receipt[3] - dispatch[1] * dispatch[2] * dispatch[3] "
            "+ audit[1] for audit in audits for receipt in receipts if receipt[0] == audit[0] "
            "for dispatch in dispatches if dispatch[0] == audit[0])",
            {
                "audits": ((5, 4, 0, 0), (5, 4, 0, 0), (6, -3, 0, 0)),
                "receipts": ((5, m, m, m),) * 23 + ((6, -m, m, m),) * 25,
                "dispatches": ((5, m, m, m),) * 29 + ((6, -m, m, m),) * 31,
            },
            2 * 23 * 29 * 4 - 25 * 31 * 3,
        ),
        (
            "scaled impressions",
            "sum(stamp[1] * stamp[2] * stamp[3] * factor[1] * factor[2] * factor[3] "
            "for stamp in impressions for factor in factors if factor[0] >= stamp[0])",
            {
                "impressions": ((2, -m, m, m),) * 24 + ((5, m, m, m),) * 4,
                "factors": ((1, m, m, m),) * 2 + ((2, m, m, m),) * 22
                + ((3, m, m, m),) * 2,
            },
            -24 * (22 + 2) * m**6,
        ),
        (
            "empty destinations",
            "sum(supply[1] * supply[2] * supply[3] * hub[1] for hub in hubs "
            "for dest in destinations if hub[0] == dest[0] "
            "for supply in supplies if supply[0] == hub[0])",
            {
                "hubs": ((4, -1, 0, 0),),
                "destinations": (),
                "supplies": ((4, m, m, m),) * 48,
            },
            0,
        ),
    )

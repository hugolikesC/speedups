"""Signed contributions at repeated thresholds in synthetic reports."""


def cases():
    # Two equal measurements qualify for two opposing adjustments above
    # the threshold. The two exact ties add a separate positive block.
    measures = ((0, 1000000, 1000000, 7),) * 2 + ((1000000, -9, 4, 1),)
    limits = ((0, 1000000, 1000000, 3), (1, 1000000, 1000000, 7),
              (-1, 1000000, 1000000, 9), (1, -1000000, 1000000, 4),
              (0, 1000000, 1000000, 3))
    below = (
        "below",
        "sum(event[1] * event[2] * band[1] * band[2] + band[3] for event in observations for band in ceilings if event[0] < band[0])",
        {"observations": measures, "ceilings": limits},
        2 * (7 + 4),
    )
    through = (
        "through",
        "sum(sample[1] * sample[2] * cap[1] * cap[2] + cap[3] for sample in samples for cap in caps if cap[0] >= sample[0])",
        {"samples": measures, "caps": limits},
        2 * (7 + 4 + 2 * (10**24 + 3)),
    )

    # Each admitted pair contributes -2**60. One tied shipment adds two
    # more pairs when the boundary becomes inclusive.
    inventory = ((0, -32768, 32768, 6), (-1000000, 13, -4, 0), (0, -32768, 32768, 6))
    adjustments = ((-1, 32768, 32768, 4),) * 4 + ((0, 32768, 32768, 4),)
    above = (
        "above",
        "sum(item[1] * item[2] * move[1] * move[2] for item in stocks for move in movements if item[0] > move[0])",
        {"stocks": inventory, "movements": adjustments},
        -(2**63),
    )
    including = (
        "including",
        "sum(batch[1] * batch[2] * debit[1] * debit[2] for batch in batches for debit in debits if debit[0] <= batch[0])",
        {"batches": inventory, "debits": adjustments},
        -10 * 2**60,
    )

    # The two zero-key postings cancel. The other match is 2**63 less one.
    exact = (
        "exact",
        "sum(lot[1] * rate[1] * lot[2] * rate[2] * lot[3] - rate[3] for lot in lots for rate in rates if lot[0] == rate[0])",
        {"lots": ((1000000, 32768, 32768, 8), (0, 1000000, 1000000, 1)),
         "rates": ((0, -1000000, 1000000, 0), (1000000, 32768, 32768, 1),
                   (-1000000, 14, 2, 9), (0, 1000000, 1000000, 0))},
        2**63 - 1,
    )

    # The repeated weights cancel across zones. A single zero factor
    # adds only the first zone's adjustment and distinguishes the tie rule.
    others = (
        "others",
        "sum(zone[1] * factor[1] * factor[2] * factor[3] * factor[3] + zone[2] for zone in zones for factor in factors if factor[0] != zone[0])",
        {"zones": ((1, 1, 3, 0), (2, -1, -1, 0)),
         "factors": ((1, 32768, 32768, 32768), (2, 32768, 32768, 32768)) * 5
                    + ((2, 0, 32768, 32768),)},
        5 * (3 - 1) + 3,
    )

    # Only the middle reading admits both a strictly lower and a strictly
    # higher reference. Three lower and two higher observations survive.
    bracket = (
        "bracket",
        "sum(point[1] * lower[1] * upper[1] * (upper[2] - lower[2]) + point[2] for point in readings for lower in floors if lower[0] < point[0] for upper in peaks if point[0] < upper[0])",
        {"readings": ((-1000000, 11, 4, 0), (0, -1000000, 19, 1), (1000000, 8, 3, 2)),
         "floors": ((-1, 1000000, -500000, 1),) * 3 + ((0, 15, 18, 2),),
         "peaks": ((0, 7, 15, 3),) + ((1, 1000000, 500000, 4),) * 2},
        6 * (19 - 10**24),
    )

    # Qualifying shipment pairs cannot contribute without a matching log.
    missing = (
        "missing",
        "sum(pack[1] * pack[2] * rule[1] * rule[2] + entry[1] for pack in shipments for rule in thresholds if pack[0] > rule[0] for entry in ledger if entry[0] == pack[3])",
        {"shipments": ((4, -1000000, 1000000, 2),),
         "thresholds": ((4, 1000000, 1000000, 0), (3, 1000000, 1000000, 0)),
         "ledger": ()},
        0,
    )
    return below, through, above, including, exact, others, bracket, missing

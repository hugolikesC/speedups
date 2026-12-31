"""Signed products in small synthetic accounting and measurement tables."""


def cases():
    return (
        (
            "minimum ledger",
            "sum(lot[0] * lot[1] * lot[2] * lot[3] for lot in adjustments)",
            {
                "adjustments": (
                    (-1000000, 1000000, 1000000, 1000000),
                    (-32768, 65536, 65536, 65536),
                    (1000000, 1000000, 1000000, 1000000),
                ),
            },
            # Opposite lot adjustments cancel. The middle exponents sum to 63.
            -(2**63),
        ),
        (
            "duplicate rebates",
            "sum(order[1] * order[2] * rebate[1] * rebate[2] for order in orders for rebate in rebates if order[0] == rebate[0])",
            {
                "orders": ((-4, 65536, 65536, 0), (-4, 65536, 65536, 0), (7, 1, 1, 0)),
                "rebates": ((7, -1, 1, 0), (8, -99, 1000000, 0), (-4, -16384, 65536, 0)),
            },
            # Two identical credits of -2^62 and a separate one-unit credit.
            -(2**63) - 1,
        ),
        (
            "late charge bands",
            "sum(-1000000 * cargo[1] * cargo[2] * band[1] for cargo in dispatches for band in penalties if band[0] < cargo[0])",
            {
                "dispatches": (
                    (1000000, 1000000, 1000000, 0),
                    (0, 1000000, 1000000, 0),
                    (-1000000, 1000000, 1000000, 0),
                ),
                "penalties": (
                    (0, 1000000, 0, 0),
                    (-1000000, 500000, 0, 0),
                    (1000000, 1000000, 0, 0),
                    (0, 1000000, 0, 0),
                ),
            },
            # Eligible band totals are 2500000, 500000 and zero.
            -3 * 10**24,
        ),
        (
            "rate correction",
            "sum(sale[0] * sale[1] * sale[2] * rate[1] - sale[0] * sale[1] * sale[2] * rate[2] + rate[3] for sale in sales for rate in rates if rate[0] == sale[3])",
            {
                "sales": ((1000000, 1000000, 1000000, 9), (777777, 888888, 999999, 2)),
                "rates": ((2, -999999, -999999, -4), (9, -1000000, -999999, 7)),
            },
            # Rate changes are -1 and zero. Flat adjustments sum to three.
            3 - 10**18,
        ),
        (
            "weighted third moment",
            "sum((sample[0] - sample[1]) * (sample[0] - sample[1]) * (sample[0] - sample[1]) * sample[2] for sample in measurements)",
            {
                "measurements": (
                    (-1000000, 1000000, 1000000, 0),
                    (65536, 0, 32768, 0),
                    (1000000, -1000000, 1000000, 0),
                    (-1, 0, 1, 0),
                ),
            },
            # Opposite extreme deviations cancel, leaving (2^16)^3 * 2^15 - 1.
            2**63 - 1,
        ),
        (
            "short position",
            "sum(position[1] * position[2] * scenario[1] * scenario[2] * change[1] for position in positions for change in movements if change[0] == position[0] for scenario in scenarios if scenario[0] != change[2])",
            {
                "positions": ((9, -1000000, 1000000, 0), (7, 11, 12, 0)),
                "movements": ((9, -1000000, 3, 0),),
                "scenarios": ((3, -1, 1, 0), (4, 1000000, 1000000, 0), (5, 1000000, 1000000, 0)),
            },
            # A negative change reverses the negative exposure in two scenarios.
            2 * 10**30,
        ),
        (
            "calibration balance",
            "sum((point[0] - point[1]) * (point[0] - point[1]) * (point[2] - point[3]) * (point[2] - point[3]) * (control[0] - control[1]) * (control[2] - control[3]) for point in residuals for control in contrasts)",
            {
                "residuals": ((-1000000, 1000000, 1000000, -1000000), (-5, 4, -13, 7)),
                "contrasts": (
                    (-1000000, 1000000, 1000000, 0),
                    (1000000, 0, 1000000, 0),
                    (1000000, 0, 1000000, 0),
                ),
            },
            # Weights -2, 1 and 1 in trillions cancel for each point.
            0,
        ),
        (
            "no eligible waiver",
            "sum(shipment[1] * shipment[2] * revision[1] * revision[2] * waiver[1] for shipment in consignments for revision in revisions if revision[0] >= shipment[0] for waiver in waivers if waiver[0] == revision[3])",
            {
                "consignments": ((1, 1000000, 1000000, 0), (2, 1, 1, 0)),
                "revisions": ((1, -1000000, 1000000, 17),),
                "waivers": (),
            },
            # A matching revision alone cannot complete a waiver request.
            0,
        ),
    )

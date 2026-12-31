"""Synthetic cross-products of signed counts from production reports."""


def cases():
    m = 1_000_000

    # The first two batches give -16*m**3 and +16*m**3. The odd
    # batch contributes 7 times -3 times 5.
    residual = (
        "opposing batches",
        "sum(batch[1] * inflow[1] * outflow[1] for batch in batches for inflow in receipts if inflow[0] == batch[0] for outflow in dispatches if outflow[0] == batch[0])",
        {
            "batches": ((17, m, 0, 0), (-9, m, 0, 0), (4, 7, 0, 0)),
            "receipts": ((17, m, 0, 0), (-9, -m, 0, 0)) * 4 + ((4, -3, 0, 0),),
            "dispatches": ((-9, -m, 0, 0), (17, -m, 0, 0)) * 4 + ((4, 5, 0, 0),),
        },
        -105,
    )

    # Both selected trimmings have weight 2**29 and both wrappers
    # have weight -2**29. The batch multiplier is eight.
    minimum = (
        "inclusive trim",
        "sum(lot[1] * trim[1] * trim[2] * wrap[1] * wrap[2] for lot in lots for trim in trimmings if trim[3] <= lot[0] for wrap in wrappers if wrap[0] > lot[2])",
        {
            "lots": ((4, 8, -2, 0),),
            "trimmings": ((0, 16384, 32768, 4),) * 2 + ((0, m, m, 5),),
            "wrappers": ((-2, m, m, 0), (-1, -16384, 32768, 0), (8, -16384, 32768, 0)),
        },
        -(1 << 63),
    )

    # Subtracting a negative stock correction doubles 2**30. The
    # rack factor supplies 2**32. Exclude the same-rack correction.
    positive = (
        "negative adjustment",
        "sum(rack[1] * rack[2] * rack[3] * (stock[1] * stock[2] - adjustment[1] * adjustment[2]) for rack in racks for stock in counts if stock[0] == rack[0] for adjustment in adjustments if adjustment[3] != rack[0])",
        {
            "racks": ((-4, 4, 32768, 32768),),
            "counts": ((-4, 32768, 32768, 0), (5, 0, -1, 0)),
            "adjustments": ((0, m, m, -4), (0, -32768, 32768, 0)),
        },
        1 << 63,
    )

    # Two grades multiply one intake and three rates multiply one
    # rejection. The two branch sums are 2*m**4 and -3*m**4.
    deep = (
        "intake and scrap",
        "sum(intake[1] * intake[2] * grade[1] * grade[2] * scrap[1] * scrap[2] * rate[1] * rate[2] for line in lines for intake in intakes if intake[0] == line[0] for grade in grades if grade[0] == intake[3] for scrap in rejects if scrap[0] == line[0] for rate in rates if rate[0] == scrap[3])",
        {
            "lines": ((1, 0, 0, 0),),
            "intakes": ((1, m, m, 32),),
            "grades": ((32, m, m, 0),) * 2 + ((33, -m, m, 0),),
            "rejects": ((1, -m, m, 33),),
            "rates": ((33, m, m, 0),) * 3 + ((32, -m, m, 0),),
        },
        -6 * m**8,
    )

    # A square minus the product of its two neighbours equals one.
    # Distributing first creates individual terms near 10**30.
    unit = (
        "one sheet difference",
        "sum(sheet[1] * sheet[2] * (front[2] * front[3] + back[2] * back[3]) * scale[1] for sheet in sheets for front in additions if front[0] == sheet[0] for back in removals if back[0] >= sheet[0] for scale in multipliers)",
        {
            "sheets": ((18, m, m, 0),),
            "additions": ((18, 0, m - 1, m - 1),),
            "removals": ((17, 0, m, m), (18, 0, -m, m - 2)),
            "multipliers": ((1, -m, 0, 0),),
        },
        -m**3,
    )

    # The lowest threshold has no qualifying lower row. At each
    # remaining threshold the two sums multiply to -m**4.
    threshold = (
        "reversed band totals",
        "sum(band[1] * lower[1] * lower[2] * upper[1] * upper[2] for band in bands for lower in lowerbands if lower[3] < band[0] for upper in upperbands if upper[3] >= band[0])",
        {
            "bands": ((-m, 4, 0, 0), (0, m, 0, 0), (1, 1 - m, 0, 0), (m, -1, 0, 0)),
            "lowerbands": ((0, m, m, -m), (0, -m, m, 0), (0, -m, m, 0), (0, 2, 3, m)),
            "upperbands": ((0, m, m, m), (0, -m, m, 0), (0, -m, m, 0), (0, 1, 2, -m)),
        },
        0,
    )

    # Six signed net changes are 1, -2, 3, -4, 5 and -6. Their
    # product has 64 terms before collecting any coefficients.
    stages = (
        "six net changes",
        "sum((pick[1] + pick[2]) * (seal[1] + seal[2]) * (lift[1] + lift[2]) * (haul[1] + haul[2]) * (dropoff[1] + dropoff[2]) * (backhaul[1] + backhaul[2]) for depot in depots for pick in picks if pick[0] == depot[0] for seal in seals if seal[0] == depot[0] for lift in lifts if lift[0] == depot[0] for haul in hauls if haul[0] == depot[0] for dropoff in dropoffs if dropoff[0] == depot[0] for backhaul in backhauls if backhaul[0] == depot[0])",
        {
            "depots": ((-8, 0, 0, 0),),
            "picks": ((-8, m, 1 - m, 0),),
            "seals": ((-8, -m, m - 2, 0),),
            "lifts": ((-8, m, 3 - m, 0),),
            "hauls": ((-8, -m, m - 4, 0),),
            "dropoffs": ((-8, m, 5 - m, 0),),
            "backhauls": ((9, m, m, 0), (-8, -m, m - 6, 0)),
        },
        -720,
    )

    # No approval means no completed tuples, regardless of the
    # positive and negative inventory changes on the other branches.
    empty = (
        "pending approval",
        "sum(-1000000 * ticket[1] * surplus[1] * surplus[2] * shortage[1] * shortage[2] * permit[1] for ticket in tickets for surplus in surpluses if surplus[0] == ticket[0] for shortage in shortages if shortage[0] == ticket[0] for permit in approvals if permit[2] >= ticket[3])",
        {
            "tickets": ((7, m, 0, 1),),
            "surpluses": ((7, m, m, 0),) * 3,
            "shortages": ((7, -m, m, 0),) * 2,
            "approvals": (),
        },
        0,
    )
    return residual, minimum, positive, deep, unit, threshold, stages, empty

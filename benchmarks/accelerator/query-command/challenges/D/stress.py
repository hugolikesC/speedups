"""Exact totals for synthetic reconciliations with repeated join keys."""


def cases():
    m = 1_000_000
    q = 65_536
    movements = (
        ((1, m, m, 0),) * 127
        + ((-1, -m, m, 0),) * 127
        + ((0, -3, 2, 0), (2, m, m, 0))
    )
    return (
        (
            "paired-bins",
            "sum(movement[1] * movement[2] * price[1] * price[2] for movement in movements for price in prices if price[0] == movement[0])",
            {
                "movements": movements,
                "prices": ((1, m, m, 0), (-1, m, m, 0)) * 2 + ((0, 5, 1, 0),),
            },
            # Both signed batches have two matches per movement. Only key 0 remains.
            -30,
        ),
        (
            "upper-limit",
            "sum(lot[1] * lot[2] * fee[3] * (fee[1] - fee[2]) for lot in lots for fee in fees if lot[0] == fee[0])",
            {
                "lots": ((101, q, q, 0), (102, q, q // 2, 0), (103, 1, 1, 0)),
                "fees": ((101, 2 * q, q, q), (102, q, 2 * q, q), (103, 4, 5, 1)),
            },
            # Gross less rebates gives q^4 - q^4/2 - 1.
            2**63 - 1,
        ),
        (
            "strict-cutoff",
            "sum(job[1] * job[2] * quote[1] * adjustment[1] - quote[3] for job in jobs for quote in quotes if quote[0] == job[0] for adjustment in adjustments if adjustment[0] < quote[2])",
            {
                "jobs": ((-3, -q, q, 0), (4, q // 4, q, 0)),
                "quotes": ((-3, q, 7, 1), (4, q, 7, 0), (4, q, 7, 0)),
                "adjustments": ((3, q, 0, 0), (7, m, 0, 0), (8, -1, 0, 0)),
            },
            # Only rank 3 applies. Two quarter credits offset half the debit.
            -(2**63) - 1,
        ),
        (
            "base-charge",
            "sum((ticket[1] * tariff[1] * unit[1] + ticket[2]) * unit[2] for ticket in tickets for tariff in tariffs if ticket[0] == tariff[0] for unit in units if unit[0] == tariff[2])",
            {
                "tickets": ((5, m, 13, 0), (5, -m, 17, 0), (6, m, -15, 0)),
                "tariffs": ((5, m, 9, 0), (6, -m, 9, 0), (5, -m, 9, 0), (6, m, 9, 0)),
                "units": ((9, m, m, 0),) * 2,
            },
            # Opposite tariffs cancel variable costs. Each fixed charge occurs four times.
            60 * m,
        ),
        (
            "squared-errors",
            "sum((reading[1] - reading[2]) * (reading[1] - reading[2]) * quality[1] * quality[2] * revision[1] for reading in readings for quality in qualities if reading[0] == quality[0] for revision in revisions if revision[0] == reading[0])",
            {
                "readings": ((-m, m, 0, 0), (m, m, 1, 0)),
                "qualities": ((-m, m, m, 0), (m, m, m, 0)),
                "revisions": ((m, -m, 0, 0), (-m, m, 0, 0)),
            },
            # The two squared deviations differ by the odd number 2m - 1.
            (2 * m - 1) * m**3,
        ),
        (
            "packing-tree",
            "sum(delivery[1] * delivery[2] * carton[1] * carton[2] * component[1] * component[2] * mass[1] for delivery in deliveries for carton in cartons if carton[0] == delivery[0] for component in components if component[0] == carton[3] for mass in masses if mass[0] == component[3])",
            {
                "deliveries": ((31, m, m, 0), (32, -m, m, 0)),
                "cartons": ((31, m, m, 1), (31, m, m, 1), (32, m, m, 3)),
                "components": ((1, m, m, 2), (3, m, m, 4)),
                "masses": ((2, m, 0, 0), (4, m, 0, 0), (4, m, 0, 0)),
            },
            # Two outbound cartons and two return mass records give opposite 2m^7 totals.
            0,
        ),
        (
            "lower-limit",
            "sum((claim[1] - refund[1]) * reserve[1] * reserve[2] * reserve[3] for claim in claims for refund in refunds if claim[0] == refund[0] for reserve in reserves if reserve[0] == claim[2])",
            {
                "claims": ((2, q, 9, 0), (2, 0, 9, 0), (-4, q // 2, 9, 0)),
                "refunds": ((2, 0, 0, 0), (2, 3 * q // 2, 0, 0), (-4, 0, 0, 0)),
                "reserves": ((9, q, q, q),),
            },
            # All four pairs at key 2 net to -q. Key -4 restores q/2 before scaling.
            -(2**63),
        ),
        (
            "empty-approvals",
            "sum(shipment[1] * shipment[2] * route[1] * route[2] + 1 for shipment in shipments for route in routes if route[0] == shipment[0] for permit in permits if permit[0] == route[3])",
            {
                "shipments": ((8, m, m, 0), (9, -m, m, 0)),
                "routes": ((8, m, m, 1), (9, m, m, 2)),
                "permits": (),
            },
            # The permit binding is required even for the constant handling fee.
            0,
        ),
    )

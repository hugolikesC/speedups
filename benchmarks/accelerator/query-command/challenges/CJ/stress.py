"""Signed inventory volume queries with irrelevant oversized lots."""


def cases():
    # Stock rows give a code, square side, height and piece count.
    # Distances are in millimetres. Multipliers can reverse a posting.
    return (
        (
            "unlisted-lot",
            "sum(shipment[1] * lot[1] * lot[1] * lot[2] * lot[3] "
            "for shipment in shipments for lot in batches if lot[0] == shipment[0])",
            {
                "shipments": ((41, 2, 0, 0), (7, -1, 0, 0), (41, 2, 0, 0)),
                "batches": ((41, 10, 3, 4), (7, 2, 5, 3))
                           + ((99, 1000000, 1000000, 1000000),) * 254,
            },
            4 * 1200 - 60,
        ),
        (
            "strict-width",
            "sum(crate[1] * crate[1] * crate[2] * crate[3] * bay[1] "
            "for bay in bays for crate in crates if crate[1] < bay[0])",
            {
                "bays": ((1000000, 2, 0, 0), (999999, 3, 0, 0)),
                "crates": ((12, 1000000, 999999, 1000000), (9, 1000000, 500000, 900000)),
            },
            0,
        ),
        (
            "tall-reversal",
            "sum(adjustment[1] * load[1] * load[1] * load[2] * load[3] "
            "for adjustment in adjustments for load in loads if load[2] > adjustment[0])",
            {
                "adjustments": ((900000, -3, 0, 0), (1000000, 7, 0, 0)),
                "loads": ((6, 1000000, 900000, 1000000), (8, 100000, 1000000, 1000)),
            },
            -3 * 10**19,
        ),
        (
            "excluded-style",
            "sum(posting[1] * pack[1] * pack[1] * pack[2] * pack[3] "
            "for posting in postings for pack in packs if posting[0] != pack[0])",
            {
                "postings": ((-9, 1000000, 0, 0), (-9, -999999, 0, 0)),
                "packs": ((0, 100000, 100000, 1000), (-9, 1000000, 1000000, 1000000),
                          (3, 5, 2, 4)),
            },
            # The two signed postings leave one copy of each allowed style.
            10**18 + 200,
        ),
        (
            "unreachable-bin",
            "sum(route[1] * batch[1] * batch[1] * batch[2] * batch[3] "
            "for route in routes for link in links if link[0] == route[0] "
            "for batch in consignments if batch[0] == link[1])",
            {
                "routes": ((1, 1, 0, 0),),
                "links": ((1, 10, 0, 0), (2, 999, 0, 0), (1, 10, 0, 0)),
                "consignments": ((999, 1000000, 1000000, 1000000),
                                 (10, 65536, 32768, 32768)),
            },
            # The repeated link admits two lots of volume 2^62.
            2**63,
        ),
        (
            "permit-empty",
            "sum(job[1] * panel[1] * panel[1] * panel[2] * panel[3] "
            "for job in jobs for panel in panels if panel[0] == job[0] "
            "for permit in permits if permit[0] == job[0])",
            {
                "jobs": ((19, 1000000, 0, 0),),
                "panels": ((19, 1000000, 1000000, 1000000),),
                "permits": (),
            },
            0,
        ),
        (
            "height-cap",
            "sum(parcel[1] * parcel[1] * parcel[2] * parcel[3] * rule[1] "
            "for parcel in parcels for rule in rules if parcel[2] <= rule[0])",
            {
                "parcels": ((53, 65536, 32768, 32768), (88, 1000000, 1000000, 1000000)),
                "rules": ((32768, -2, 0, 0),),
            },
            -(2**63),
        ),
        (
            "side-correction",
            "sum((sample[1] * sample[1] - gauge[1] * gauge[1]) * sample[2] * sample[3] "
            "for sample in samples for gauge in gauges if sample[2] >= gauge[0])",
            {
                "samples": ((0, 1000000, 999999, 1000000), (1, 1000000, 1000000, 1000000)),
                "gauges": ((1000000, 999999, 0, 0),),
            },
            # The square areas differ by the sum of their consecutive sides.
            1999999 * 10**12,
        ),
    )

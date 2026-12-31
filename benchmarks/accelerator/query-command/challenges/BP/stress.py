"""Eight exact accounting and measurement sums with signed corrections."""


def cases():
    # The expanded fourth power has coefficients 1, 4, 6, 4, 1.
    quartic = (
        "channel moment",
        "sum(gauge[3] * ((gauge[1] + gauge[2]) * (gauge[1] + gauge[2]) * (gauge[1] + gauge[2]) * (gauge[1] + gauge[2]) - gauge[1] * gauge[1] * gauge[1] * gauge[1] - 4 * gauge[1] * gauge[1] * gauge[1] * gauge[2] - 6 * gauge[1] * gauge[1] * gauge[2] * gauge[2] - 4 * gauge[1] * gauge[2] * gauge[2] * gauge[2] - gauge[2] * gauge[2] * gauge[2] * gauge[2]) for gauge in gauges)",
        {"gauges": (
            (7, 1000000, 999999, 83),
            (8, -1000000, 1000000, 19),
            (9, 634912, -987321, 207),
            (10, -999998, -999997, 51),
        )},
        0,
    )

    # Gross less retained revenue equals the invoiced allowance for each plan.
    invoice_balance = (
        "three allocations",
        "sum(invoice[1] * invoice[2] * tariff[1] * tariff[2] - invoice[1] * invoice[2] * tariff[1] * tariff[3] - invoice[1] * invoice[2] * tariff[1] * invoice[3] for invoice in invoices for tariff in tariffs if tariff[0] == invoice[0])",
        {
            "invoices": (
                (1, 820000, 600000, 650000),
                (2, 950000, 780000, -250000),
                (1, 820000, 600000, 650000),
                (77, 1000000, 1000000, 1000000),
            ),
            "tariffs": (
                (2, 700000, 100000, 350000),
                (1, 1000000, 900000, 250000),
                (1, 500000, 850000, 200000),
            ),
        },
        0,
    )

    # The four half-million deviations have net weight zero. The only
    # other nonzero deviation has magnitude one and unit weight.
    moment = (
        "sixth moment correction",
        "sum(reading[3] * (reading[1] - reading[2]) * (reading[1] - reading[2]) * (reading[1] - reading[2]) * (reading[1] - reading[2]) * (reading[1] - reading[2]) * (reading[1] - reading[2]) for reading in readings)",
        {"readings": (
            (101, 1000000, 500000, 750000),
            (101, 1000000, 500000, 750000),
            (102, -1000000, -500000, -900000),
            (103, 350000, 850000, -600000),
            (104, 1000000, 1000000, 1000000),
            (105, -1000000, -999999, 1),
        )},
        1,
    )

    # The first four transfers qualify at 0, 1, 2 and 3 tiers. Their
    # signed weights cancel. The last debit has exponents 14+15+15+19.
    thresholds = (
        "tiered debit",
        "sum(transfer[1] * transfer[2] * transfer[3] * tier[1] for transfer in transfers for tier in tiers if transfer[0] > tier[0])",
        {
            "transfers": (
                (-1, 524288, 524288, 524288),
                (0, 524288, 524288, 524288),
                (1, 524288, 524288, 524288),
                (2, -524288, 524288, 524288),
                (0, -16384, 32768, 32768),
            ),
            "tiers": ((-1, 524288, 0, 0), (0, 524288, 0, 0),
                      (1, 524288, 0, 0), (2, 17, 0, 0)),
        },
        -(2**63),
    )

    # Corrections of +3, -2 and -1 leave eight shipments per region.
    # Two regions and three multiplicities of eight yield 1024 units of 2^53.
    regions = (
        "out of region",
        "sum(shipment[1] * shipment[2] * factory[1] * unit[1] for shipment in shipments for factory in factories if factory[0] != shipment[0] for unit in units if unit[0] == factory[2])",
        {
            "shipments": tuple((r, 8192 * k, 8192, 0) for r in (0, 1)
                               for k in (1,) * 8 + (3, -2, -1)),
            "factories": ((0, 8192, 8, 0), (1, 8192, 9, 0)) * 8,
            "units": ((9, 16384, 0, 0), (8, 16384, 0, 0)) * 8,
        },
        2**63,
    )

    # Batch balances are 0, 800000, -800000 and -1. The two scene
    # groups contribute 100 copies with identical downstream choices.
    renders = (
        "render cancellations",
        "sum((batch[1] + batch[2] - batch[3]) * scene[1] * angle[1] * layer[1] * track[1] * frame[1] * tile[1] * sample[1] for batch in batches for scene in scenes if scene[0] == batch[0] for angle in angles if angle[0] == scene[2] for layer in layers if layer[0] == scene[3] for track in tracks if track[0] == batch[0] for frame in frames if frame[0] == track[2] for tile in tiles if tile[0] == frame[2] for sample in samples if sample[0] == tile[2])",
        {
            "batches": ((1, 80, 20, 100), (1, 600000, 300000, 100000),
                        (1, 100000, 0, 900000), (1, 4, 5, 10)),
            "scenes": ((1, 80, 4, 8), (1, 20, 4, 8)),
            "angles": ((4, 16, 0, 0),),
            "layers": ((8, 32, 0, 0),),
            "tracks": ((1, 4, 5, 0),),
            "frames": ((5, 500000, 6, 0),),
            "tiles": ((6, 250000, 9, 0),),
            "samples": ((9, 2048, 0, 0),),
        },
        -100 * 16 * 32 * 4 * 500000 * 250000 * 2048,
    )

    # Summed signals are proportional to (1, 2, 3). Both axes receive
    # the same total gain and sum to a multiple of (-5, 1, 1).
    projection = (
        "balanced axes",
        "sum(-1000000 * (signal[1] * axis[1] + signal[2] * axis[2] + signal[3] * axis[3]) * gain[1] for signal in signals for axis in axes for gain in gains if gain[0] == axis[0])",
        {
            "signals": ((11, 300000, 100000, 900000), (12, 100000, 700000, 300000)),
            "axes": ((1, -800000, 400000, -100000), (2, -200000, -200000, 300000)),
            "gains": ((1, 500000, 0, 0), (2, 1000000, 0, 0), (1, 500000, 0, 0)),
        },
        0,
    )

    # No final credit can match, even where the first two tables do.
    empty = (
        "missing credits",
        "sum((parcel[1] + parcel[2] - parcel[3]) * route[1] * route[2] * route[3] * credit[2] for parcel in parcels for route in routes if route[0] >= parcel[0] for credit in credits if credit[0] == parcel[0])",
        {
            "parcels": ((1, 500000, 500000, 1000000), (2, 700000, 650000, 850000)),
            "routes": ((2, 1000000, 1000000, 1000000), (1, 800000, 800000, 800000)),
            "credits": (),
        },
        0,
    )
    return quartic, invoice_balance, moment, thresholds, regions, renders, projection, empty

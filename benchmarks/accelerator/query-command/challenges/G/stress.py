"""Synthetic integer analytics with offsets, repeated dimensions and reversals."""


def cases():
    # Six factors yield 64 signed terms. Only the small residuals survive.
    block = (
        (7, 999999, 4, 1), (7, 999999, 4, 1), (7, 999997, 5, 2),
        (-2, -999998, 3, 3), (-2, -1000000, 1, 4),
        (0, 500000, 1, 7), (8, 0, 13, 5), (0, 500000, 9, 8),
    )
    residuals = (
        "sixth-residual",
        "sum(reading[2] * (reading[1] - target[1]) * (reading[1] - target[1]) * (reading[1] - target[1]) * (reading[1] - target[1]) * (reading[1] - target[1]) * (reading[1] - target[1]) for reading in readings for target in targets if reading[0] == target[0])",
        {"readings": block * 32,
         "targets": ((7, 1000000, 0, 0), (-2, -999999, 0, 0), (0, 500000, 0, 0))},
        32 * (2 * 4 + 5 * 3**6 + 3 + 1),
    )

    # Signed quantities, unit cents plus fee, discount and tax in basis
    # points. Reversals leave three refunded items before either division.
    charge = (7, 800000, 987600, 1250)
    credit = (7, -800000, 987600, 1250)
    reversals = (
        "invoice-reversals",
        "sum(line[1] * (line[2] + rate[1]) * (10000 - line[3]) * (10000 + rate[2]) for line in ledger for rate in tariffs if rate[0] == line[0])",
        {"ledger": (charge, charge, (13, -3, 99, 0), credit, credit),
         "tariffs": ((7, 12400, 1750, 0), (13, 0, 0, 0))},
        -3 * 99 * 10000**2,
    )

    # Every square parcel gets both side pads and both end pads. A load
    # equal to the liner rating fails the strict clearance rule.
    parcels = (
        "liner-clearance",
        "sum(load[3] * (load[1] + 2 * liner[1]) * (load[1] + 2 * liner[1]) * (load[2] + 2 * liner[2]) for load in shipments for liner in liners if liner[0] > load[0])",
        {"shipments": ((40, 980000, 900000, 12), (40, 980000, 900000, 12),
                       (65, 740000, 600000, 15), (80, 1000000, 1000000, 99)),
         "liners": ((40, 500, 500, 1), (65, 10000, 50000, 2),
                    (80, 30000, 20000, 3), (80, 30000, 20000, 3))},
        24 * (1000000**3 + 2 * 1040000**2 * 940000) + 30 * 800000**2 * 640000,
    )

    # The two flanking bins cancel. The zero bin supplies 64 copies of
    # the cube of -2^19 relative to the converter midpoint.
    skew = (
        "midpoint-skew",
        "sum(bucket[1] * (bucket[0] - 524288) * (bucket[0] - 524288) * (bucket[0] - 524288) for bucket in histogram)",
        {"histogram": ((0, 64, 0, 0), (524289, 5, 1, 0),
                       (524287, 5, 2, 0), (524288, 1000000, 3, 0))},
        -(2**63),
    )

    # Count all pixel pairs across eight pairs of square images. Each
    # last coordinate is inclusive, so each image contains 2^30 pixels.
    pixels = (
        "pixel-pairs",
        "sum((scan[0] + 1) * (scan[0] + 1) * scan[1] * (chart[0] + 1) * (chart[0] + 1) * chart[1] for scan in captures for chart in patterns)",
        {"captures": ((32767, 2, 18, 0), (32767, 2, 18, 0)),
         "patterns": ((32767, 2, 5, 0),)},
        2**63,
    )

    # Square extrusion stock, measured in micrometres. Compute the
    # volume after the change minus the volume before it for each run.
    resizing = (
        "extrusion-change",
        "sum((part[1] - part[2]) * (part[1] + part[2]) * (part[3] + run[1]) * run[2] for part in sections for run in batches if part[0] == run[0])",
        {"sections": ((14, 20000, 32000, 480000), (21, 11000, 10000, 395000)),
         "batches": ((14, 20000, 100000, 1), (21, 5000, 1000, 2), (87, 25000, 100000, 3))},
        (20000**2 - 32000**2) * 500000 * 100000 + (11000**2 - 10000**2) * 400000 * 1000,
    )

    # A gain adjustment in parts per million is applied before squaring.
    # No interval was flagged, so there is no weighted error to report.
    empty = (
        "unflagged-sensors",
        "sum((trace[1] + trace[2]) * (trace[1] + trace[2]) * (1000000 + gain[1]) * (1000000 + gain[1]) * flag[1] for trace in records for gain in corrections if gain[0] == trace[0] for flag in incidents if flag[0] == trace[0])",
        {"records": ((17, 1000000, 97, 4), (17, -1000000, -97, 5)),
         "corrections": ((17, 1400, 0, 0),), "incidents": ()},
        0,
    )

    # Flat elevation patches store zone, millimetres and the final row
    # and column indices. Opposite cross-zone pairs cancel. One extra
    # origin sees two equally sized patches at +/-30000 and one cell at +1.
    patches = ((1, 10000, 4095, 4095), (2, 80000, 4095, 4095),
               (3, 20000, 4095, 4095), (4, 50001, 0, 0))
    elevation = (
        "cross-zone-rise",
        "sum((dest[1] - start[1]) * (start[2] + 1) * (start[3] + 1) * (dest[2] + 1) * (dest[3] + 1) for start in origins for dest in destinations if start[0] != dest[0])",
        {"origins": patches + ((1, 50000, 0, 0),), "destinations": patches},
        1,
    )

    return residuals, reversals, parcels, skew, pixels, resizing, empty, elevation

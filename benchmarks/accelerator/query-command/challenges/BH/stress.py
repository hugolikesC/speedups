"""Signed fixed-point measurements and exact high-order totals."""


def cases():
    # Every independent channel has a net reading of -512.
    channels = {}
    for i in range(1, 8):
        scale = 1000001 - i
        channels["channel" + str(i)] = ((-scale, 0, 0, 0), (scale - 512, 0, 0, 0))

    # Batch 0 has seven net factors of -256 and one of +128.
    # Batch 1 contributes a single negative unit.
    stages = {}
    for i in range(1, 9):
        scale = 999800 - i
        stages["stage" + str(i)] = (
            (0, -scale, 0, 0),
            (0, scale + (128 if i == 8 else -256), 0, 0),
            (1, 1 if i == 8 else -1, 0, 0),
        )

    # Ledger weights of opposite sign erase the same very large moment.
    readings = (-999999, -1000000, -999997)
    ledger = (
        (1000000,) + readings,
        (8, -1024, -1024, -1024),
        (-1000000,) + readings,
        (-1, -1, -1, -1),
    )

    # Four adjacent-time pairs and three pairs ending at the last sample.
    early = ((-1000000, -1000000, 0, 0),) * 2 + (
        (-999999, -999999, 0, 0), (1000000, -999997, 0, 0),
    )
    late = (
        (-1000000, -999995, 0, 0),
        (-999999, -999996, 0, 0),
        (-999999, -999996, 0, 0),
        (1000000, -999998, 0, 0),
    )
    lagged = 4 * (-1000000)**3 * 999996**4
    lagged += (2 * (-1000000)**3 + (-999999)**3) * 999998**4

    # m*(m-2) - (m-1)^2 is -1. Identical columns give zero instead.
    matrices = tuple((-m, 2 - m, 1 - m, 1 - m) for m in range(999777, 1000001))
    matrices += ((-1000000,) * 4,) * 32

    # The first drift admits the low threshold only, the other admits all.
    levels = ((1, -999995, 0, 0), (2, -999996, 0, 0),
              (2, -999996, 0, 0), (3, -999997, 0, 0))
    drifts = ((1, -999998, -1000000, 0), (2, -999999, 1000000, 0))
    biases = ((-1000000, -1000000, 0, 0),) + ((1000000, -999994, 0, 0),) * 2
    weighted = 1000000 * (
        999998**2 * (2 * 999996**3 + 999997**3) * 1000000**2
        + 999999**2 * (999995**3 + 999997**3) * (1000000**2 + 2 * 999994**2)
    )

    return (
        (
            "channel floor",
            "sum(a1[0] * a2[0] * a3[0] * a4[0] * a5[0] * a6[0] * a7[0] "
            "for a1 in channel1 for a2 in channel2 for a3 in channel3 "
            "for a4 in channel4 for a5 in channel5 for a6 in channel6 for a7 in channel7)",
            channels,
            -(2**63),
        ),
        (
            "one below the floor",
            "sum(b1[1] * b2[1] * b3[1] * b4[1] * b5[1] * b6[1] * b7[1] * b8[1] "
            "for b1 in stage1 for b2 in stage2 if b2[0] == b1[0] "
            "for b3 in stage3 if b3[0] == b2[0] for b4 in stage4 if b4[0] == b3[0] "
            "for b5 in stage5 if b5[0] == b4[0] for b6 in stage6 if b6[0] == b5[0] "
            "for b7 in stage7 if b7[0] == b6[0] for b8 in stage8 if b8[0] == b7[0])",
            stages,
            -(2**63) - 1,
        ),
        (
            "ledger ceiling",
            "sum(r[0] * r[1] * r[2] * r[3] * r[1] * r[2] * r[3] for r in ledger)",
            {"ledger": ledger},
            2**63 - 1,
        ),
        (
            "strict lag moment",
            "sum(p[1] * p[1] * p[1] * q[1] * q[1] * q[1] * q[1] "
            "for p in early for q in late if p[0] < q[0])",
            {"early": early, "late": late},
            lagged,
        ),
        (
            "sixth determinant moment",
            "sum((m[0] * m[1] - m[2] * m[3]) * (m[0] * m[1] - m[2] * m[3]) * "
            "(m[0] * m[1] - m[2] * m[3]) * (m[0] * m[1] - m[2] * m[3]) * "
            "(m[0] * m[1] - m[2] * m[3]) * (m[0] * m[1] - m[2] * m[3]) for m in matrices)",
            {"matrices": matrices},
            224,
        ),
        (
            "weighted thresholds",
            "sum(-1000000 * lvl[1] * lvl[1] * lvl[1] * d[1] * d[1] * f[1] * f[1] "
            "for lvl in levels for d in drifts if d[0] != lvl[0] for f in biases if f[0] <= d[2])",
            {"levels": levels, "drifts": drifts, "biases": biases},
            weighted,
        ),
        (
            "fourth moment change",
            "sum(v[0] * v[0] * v[0] * v[0] - v[1] * v[1] * v[1] * v[1] for v in revisions)",
            {"revisions": ((-999999, -1000000, 0, 0),) * 2},
            -2 * 1999999 * (999999**2 + 1000000**2),
        ),
        (
            "missing calibration",
            "sum(h[1] * h[1] * h[1] * h[1] * j[1] * k[1] for h in samples "
            "for j in sensors if j[0] == h[0] for k in calibrations if k[0] == j[0])",
            {"samples": ((1, -1000000, 0, 0),) * 3,
             "sensors": ((1, -999998, 0, 0),), "calibrations": ()},
            0,
        ),
    )

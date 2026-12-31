"""Fixed affine blocks with overlapping names and hand-derived rows."""


def cases():
    return (
        (
            "carry",
            "lot,lotA=lotA,lot+1",
            ("lot", "lotA"),
            ((0, 1, 0), (1, 0, 1)),
        ),
        (
            "digits",
            "rack1+=rack10-rack+3\n"
            "rack100,rack=rack1+2*rack100,rack10-rack1\n"
            "rack10-=rack",
            ("rack10", "rack", "rack1", "rack100"),
            ((1, -1, 1, 0, 3),
             (0, 1, -1, 0, -3),
             (1, -1, 1, 0, 3),
             (1, -1, 1, 2, 3)),
        ),
        (
            "separators",
            "tray_20 = (tray_2 - tray_) * (3 - 5) + tray\n"
            "tray_ *= -3\n"
            "tray, tray_2 = tray_20-tray_, tray+tray_2",
            ("tray_", "tray_2", "tray", "tray_20"),
            ((-3, 0, 0, 0, 0),
             (0, 1, 1, 0, 0),
             (5, -2, 1, 0, 0),
             (2, -2, 1, 0, 0)),
        ),
        (
            "capitals",
            "fee,Fee=Fee- -2,fee-2\n"
            "feeTax += 3*fee - Fee\n"
            "FeeTax -= feeTax - (Fee + fee)",
            ("fee", "Fee", "feeTax", "FeeTax"),
            ((0, 1, 0, 0, 2),
             (1, 0, 0, 0, -2),
             (-1, 3, 1, 0, 8),
             (2, -2, -1, 1, -8)),
        ),
        (
            "limits",
            "cost01 = cost01+(cost0-cost)*(1000000*1000000+1)"
            "+(cost-cost0)*(1000000*1000000)\n"
            "cost0 = -1000000*cost+1000000\n"
            "cost *= 1000*1000\n"
            "cost -= 1000000",
            ("cost", "cost0", "cost01"),
            ((1000000, 0, 0, -1000000),
             (-1000000, 0, 0, 1000000),
             (-1, 1, 1, 0)),
        ),
        (
            "erasure",
            "stockInBox,stockIn=stockIn+stock,stockInBox-1\n"
            "stockInBox2 = stockInBox-stock\n"
            "stockInBox *= (8-8)\n"
            "stockIn = stockInBox2 + stockIn\n"
            "stock -= stockInBox2\n"
            "stockInBox2 = -7",
            ("stock", "stockIn", "stockInBox", "stockInBox2", "stockInBox20"),
            ((1, -1, 0, 0, 0, 0),
             (0, 1, 1, 0, 0, -1),
             (0, 0, 0, 0, 0, 0),
             (0, 0, 0, 0, 0, -7),
             (0, 0, 0, 0, 1, 0)),
        ),
        (
            "dozen",
            "meter += 1\n"
            "meterA += meter\n"
            "meterAB -= meterA\n"
            "meterA -= meter\n"
            "meter -= 1\n"
            "meterAB += meterA\n"
            "meter,meterA = meterA,meter\n"
            "meterA += meterAB\n"
            "meterAB *= -1\n"
            "meter += meterA\n"
            "meterA -= meterAB\n"
            "meterAB, meter = meter, meterAB",
            ("meter", "meterA", "meterAB"),
            ((1, 0, -1, 1),
             (-1, 0, 2, -2),
             (0, 1, 1, -1)),
        ),
        (
            "tenway",
            "bay1,bay10,bay100,bay2,bay20,bay200,bay3,bay30,bay300,bay = "
            "bay,bay1,bay10,bay100,bay2,bay20,bay200,bay3,bay30+1,bay300-1\n"
            "bay += bay1 - bay10\n"
            "bay20, bay2 = bay2 + bay20, bay2 - bay20\n"
            "bay300 *= 2\n"
            "bay30 -= bay3 + bay300",
            ("bay", "bay1", "bay10", "bay100", "bay2", "bay20", "bay200",
             "bay3", "bay30", "bay300"),
            ((1, -1, 0, 0, 0, 0, 0, 0, 0, 1, -1),
             (1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0),
             (0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0),
             (0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0),
             (0, 0, 0, 1, -1, 0, 0, 0, 0, 0, 0),
             (0, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0),
             (0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0),
             (0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0),
             (0, 0, 0, 0, 0, 0, -1, 1, -2, 0, -2),
             (0, 0, 0, 0, 0, 0, 0, 0, 2, 0, 2)),
        ),
    )

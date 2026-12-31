"""Signed range totals with cancellations inside rows and across whole jobs."""

from math import comb


def _margin():
    # Sum the last dimension of each small packing plan as a triangular number.
    total = 0
    for a in range(3):
        for b in range(a + 1):
            for c in range(b + 1):
                for d in range(2 * a + b):
                    count = 1 + a + 2 * c + d
                    margin = 33 * (a + c) - 19 * (b + d)
                    total += margin * (count * (count + 1) // 2) - 13 * count
    return total


def _meter():
    # Accumulate the debit, credit and adjustment in separate ledgers.
    debit = credit = adjustment = 0
    for i in range(7):
        for j in range(i + 2):
            for k in range(3 + 2 * i + 3 * j):
                debit += 11 * (k - i)**2
                credit += 13 * (k - j)**2
                adjustment += 7
    return debit - credit - adjustment


def cases():
    n = 10**15
    return (
        # Consecutive changes in the ninth raw moment telescope.
        ("moment-drift",
         "sum(weight * (i * i * i * i * i * i * i * i * i - "
         "(i + 1) * (i + 1) * (i + 1) * (i + 1) * (i + 1) * "
         "(i + 1) * (i + 1) * (i + 1) * (i + 1)) for i in range(1000000000000000))",
         {"weight": 1_000_000}, -1_000_000 * n**9),

        # Reflecting a five-slot schedule swaps the first and last gaps.
        ("slot-gaps",
         "sum((early * (a - b) * (a - b) + late * (d - e) * (d - e)) * "
         "(a - e) * (a - e) * (b - d) - 1 for a in range(1000000000000000) "
         "for b in range(a) for c in range(b) for d in range(c) for e in range(d))",
         {"early": 1_000_000, "late": -1_000_000}, -comb(n, 5)),

        # For m = 3 + 8*i items the odd charges total fee*m*m.
        # The matching credit leaves a single negative unit per item.
        ("ramp-credit",
         "sum(fee * (2 * j + 1) + rebate * i - offset "
         "for i in range(1000000000000000) for j in range(3 + 8 * i))",
         {"fee": 125_000, "rebate": -1_000_000, "offset": 375_001}, -n * (4 * n - 1)),

        # The only tray index j is zero, leaving no positions for k.
        ("empty-trays",
         "sum((packing * (i + 1) + refund * (l + 1)) * (k + 1) "
         "for i in range(1000000000000000) for j in range(1) "
         "for k in range(8 * j) for l in range(2 + i + k))",
         {"packing": 975, "refund": -983}, 0),

        ("lot-margin",
         "sum((sale * (a + c) - handling * (b + d)) * (e + 1) + correction "
         "for a in range(3) for b in range(1 + a) for c in range(1 + b) "
         "for d in range(2 * a + b) for e in range(1 + a + 2 * c + d))",
         {"sale": 33, "handling": 19, "correction": -13}, _margin()),

        ("meter-deltas",
         "sum(-7 + charge * (k - i) * (k - i) - credit * (k - j) * (k - j) "
         "for i in range(7) for j in range(2 + i) for k in range(3 + 2 * i + 3 * j))",
         {"charge": 11, "credit": 13}, _meter()),

        # Swapping the reading indices reverses the weighted discrepancy.
        ("pair-bias",
         "sum((x - y) * (x - y) * (x - y) * (x + y + bias) "
         "for x in range(1000000000000000) for y in range(1000000000000000))",
         {"bias": -197}, 0),

        # The calibration identity z*z - (z+1)*(z-1) leaves one unit.
        ("calibration",
         "sum(gain * i * gain * i - (gain * i + 1) * (gain * i - 1) "
         "for i in range(999999999999937))",
         {"gain": 999_983}, n - 63),
    )

"""Eight signed aggregates with large products and small residuals."""

from math import comb, factorial


def _render_credit(credit, runs):
    total = 0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                for d in range(2):
                    slots = 999999999999981 + 8 * a + 7 * b + 5 * c + 3 * d
                    pair = slots * (slots + 1)
                    total += pair * pair * (2 * pair - 1) // 12
    return total * credit * runs


def _returns(rebate, units, adjustment):
    debit = rebate * units**3
    total = 0
    for order in range(5):
        for route in range(2 * order + 1):
            for bin_id in range(order + 3 * route):
                damage = debit * (bin_id - order)**2
                for count in range(1, 3 + 4 * order + route):
                    total += damage * count + adjustment * (order - route)
    return total


def _release(edge):
    total = 0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                total -= edge**4
                if a and b and c:
                    total -= 1
    return total


def cases():
    n = 10**15
    lots = 999983
    fee, units = 750001, 1000000
    credit, runs = -999979, 900007
    rebate, volume, adjustment = -987653, 900001, 97
    edge = 32768
    return (
        (
            "catalog-credit",
            "sum(-1000000 * lots * i * (i - 1) * (i - 2) * (i - 3) * (i - 4) "
            "* (i - 5) * (i - 6) * (i - 7) * (i - 8) for i in range(1000000000000000))",
            {"lots": lots},
            -1000000 * lots * factorial(9) * comb(n, 10),
        ),
        (
            "mirror-debit",
            "sum((scale * (j - i)) * (scale * (j - i)) * (scale * (j - i)) "
            "* (scale * (j - i)) * (scale * (j - i)) * (scale * (j - i)) "
            "* (scale * (j - i)) - 1 for i in range(1000000000000000) "
            "for j in range(1 + 2 * i))",
            {"scale": 1000000},
            -(n * n),
        ),
        (
            "shipment-span",
            "sum((t - p) * fee * units for p in range(1000000000000000) "
            "for q in range(0 + p) for r in range(0 + q) for s in range(0 + r) "
            "for t in range(0 + s))",
            {"fee": fee, "units": units},
            -4 * fee * units * comb(n + 1, 6),
        ),
        (
            "render-credit",
            "sum(credit * runs * (m + 1) * (m + 1) * (m + 1) * (m + 1) * (m + 1) "
            "for a in range(2) for b in range(2) for c in range(2) for d in range(2) "
            "for m in range(999999999999981 + 8 * a + 7 * b + 5 * c + 3 * d))",
            {"credit": credit, "runs": runs},
            _render_credit(credit, runs),
        ),
        (
            "panel-loss",
            "sum((scale * scale * scale * scale * (i + 1) - 1) "
            "* (scale * scale * scale * scale * (i + 1) + 1) "
            "- (scale * scale * scale * scale * (i + 1)) "
            "* (scale * scale * scale * scale * (i + 1)) for i in range(37))",
            {"scale": 999999},
            -37,
        ),
        (
            "empty-shift",
            "sum(-1000000 * rate * rate * (i + j + 1) * (k + 1) "
            "for i in range(1000000000000000) for j in range(1000000000000000 + 8 * i) "
            "for k in range(0))",
            {"rate": 835009},
            0,
        ),
        (
            "return-adjustment",
            "sum(rebate * volume * volume * volume * (k - i) * (k - i) * (l + 1) "
            "+ adjustment * (i - j) for i in range(5) for j in range(1 + 2 * i) "
            "for k in range(0 + i + 3 * j) for l in range(2 + 4 * i + j))",
            {"rebate": rebate, "volume": volume, "adjustment": adjustment},
            _returns(rebate, volume, adjustment),
        ),
        (
            "storage-release",
            "sum(-1 * edge * edge * edge * edge - i * j * k "
            "for i in range(2) for j in range(2) for k in range(2))",
            {"edge": edge},
            _release(edge),
        ),
    )

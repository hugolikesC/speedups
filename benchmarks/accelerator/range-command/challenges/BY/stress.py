"""Exact reconciliation totals for large credits and nearly offsetting fees."""


def cases():
    n = 10**15
    # Bill a slot against its reflected partner in the same row.
    rate = -999983
    slot_total = 0
    for row in range(7):
        for slot in range(row):
            partner = row - 1 - slot
            slot_total += (slot - partner) * (rate**4 + slot * partner)
            slot_total += row - 4

    # Charge each route once in each direction at the same fixed-point rate.
    shift = -1000000
    route_total = 0
    for origin in range(4):
        for destination in range(4):
            for leg in range(origin + destination):
                weight = (shift + leg)**6
                route_total += origin * weight - destination * weight + leg - 1

    return (
        (
            "capacity-credit",
            "sum((i + 1) * (i + 1) * (i + 1) - i * i * i - scale * scale * scale * scale * scale + 1 for i in range(1000000000000000))",
            {"scale": 1000000},
            n,
        ),
        (
            "tier-balance",
            "sum(6 * j + 3 - 4 * batch * batch * batch for i in range(1000000000000000) for j in range(1 + 2 * i))",
            {"batch": 100000},
            -n,
        ),
        (
            "tail-fee",
            "sum((-1 + 2 * i) * ((j - batch * batch * batch) * (j - batch * batch * batch) + 1) for i in range(2) for j in range(1000000000000000 + i))",
            {"batch": 100000},
            1,
        ),
        (
            "catalogue-audit",
            "sum((35 * (i - 2) * (i - 2) - 155) * (i - 2) * (i - 2) + 72 for i in range(5) for j in range(1000000000000000 + i) for k in range(1000000000000000 + i) for l in range(1000000000000000 + i) for m in range(1000000000000000 + i))",
            {},
            12 * 24,
        ),
        (
            "option-overlap",
            "sum((2 * i - 1) * (1 - 2 * j) * m for i in range(2) for j in range(2) for k in range(3) for l in range(4) for m in range(1000000000000000 + 8 * i + 7 * j + 2 * k + 5 * l))",
            {},
            -8 * 7 * 3 * 4,
        ),
        (
            "slot-credit",
            "sum((2 * j + 1 - i) * (rate * rate * rate * rate + j * (i - 1 - j)) + i - 4 for i in range(7) for j in range(0 + i))",
            {"rate": rate},
            slot_total,
        ),
        (
            "route-fees",
            "sum((i - j) * (shift + k) * (shift + k) * (shift + k) * (shift + k) * (shift + k) * (shift + k) + k - 1 for i in range(4) for j in range(4) for k in range(0 + i + j))",
            {"shift": shift},
            route_total,
        ),
        (
            "empty-window",
            "sum((x + y + z) * (price * w - 7) - 17 for x in range(1000000000000000) for y in range(0 + 6 * x) for z in range(0 + 8 * x + 8 * y) for w in range(0))",
            {"price": -13},
            0,
        ),
    )

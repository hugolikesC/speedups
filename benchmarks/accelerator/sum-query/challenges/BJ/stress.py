"""Subtraction with negative literals, from one row to mixed products."""


def cases():
    ledger = ((5, 3, 0, 0), (5, 3, 0, 0), (-7, -2, 0, 0), (0, 10, 0, 0))
    yield (
        "rebate",
        "sum(line[0] - -7 - line[1] for line in ledger)",
        {"ledger": ledger},
        sum(line[0] - -7 - line[1] for line in ledger),
    )
    yield (
        "nested",
        "sum(line[0] - (-7 - line[1]) for line in ledger)",
        {"ledger": ledger},
        sum(line[0] - (-7 - line[1]) for line in ledger),
    )

    tickets = ((1, 2, 0, 0), (2, -1, 0, 0), (3, 2, 0, 0), (4, 0, 0, 0))
    slips = ((0, 0, 2, 0), (0, 0, 2, 0), (0, 0, -1, 0))
    yield (
        "constant",
        "sum(-5 - (-11 - -2) for ticket in tickets for slip in slips if ticket[1] == slip[2])",
        {"tickets": tickets, "slips": slips},
        sum(-5 - (-11 - -2) for ticket in tickets for slip in slips if ticket[1] == slip[2]),
    )

    batches = ((0, 2, -1, 0), (2, -5, 0, 3), (2, -5, 0, 3), (-1, -3, 2, 1))
    rates = ((-1, 0, 1, 0), (0, 0, -4, 0), (2, 0, 0, 0))
    yield (
        "weighted",
        "sum((batch[1] - -3) * (-2 - rate[2]) - -4 for batch in batches for rate in rates if batch[0] <= rate[0])",
        {"batches": batches, "rates": rates},
        sum((batch[1] - -3) * (-2 - rate[2]) - -4
            for batch in batches for rate in rates if batch[0] <= rate[0]),
    )

    limits = ((1000000, 1000000, 0, 0), (-1000000, 1000000, 0, 0), (-1000000, -1000000, 0, 0))
    yield (
        "extremes",
        "sum((entry[0] - -1000000) * -1000000 * (entry[1] - -1000000) * -3 - -1 for entry in limits)",
        {"limits": limits},
        sum((entry[0] - -1000000) * -1000000 * (entry[1] - -1000000) * -3 - -1
            for entry in limits),
    )

    roots = ((1, 7, 0, 3), (2, -4, 0, 3), (2, -4, 0, 3))
    debits = ((0, 2, 0, 1), (1, -5, 2, 1), (1, -5, 2, 1))
    links = ((0, 9, 0, 0), (1, 0, 0, 0), (1, 0, 0, 0), (2, 7, 0, 0))
    yield (
        "residual",
        "sum((base[1] - (-3 - debit[1])) - ((base[1] - -3) + debit[1]) - -2 for base in roots for debit in debits if debit[0] < base[0] for link in links if link[0] != debit[0])",
        {"roots": roots, "debits": debits, "links": links},
        sum((base[1] - (-3 - debit[1])) - ((base[1] - -3) + debit[1]) - -2
            for base in roots for debit in debits if debit[0] < base[0]
            for link in links if link[0] != debit[0]),
    )

    costs = ((7, 6, 0, 0), (-3, 2, 0, 0))
    bands = ()
    yield (
        "empty",
        "sum(-0 - (-9 - cost[0]) - -1 for cost in costs for band in bands if band[2] > cost[1])",
        {"costs": costs, "bands": bands},
        sum(-0 - (-9 - cost[0]) - -1 for cost in costs for band in bands if band[2] > cost[1]),
    )

    lefts = ((0, -2, -4, 1), (2, -4, -4, 2), (-1, 0, 0, 2))
    rights = ((-3, -5, -7, 1), (-3, -5, -7, 1), (-1, -5, -7, 2))
    yield (
        "expanded",
        "sum((a[0] - -1) * (-2 - b[0]) * (a[1] - -3) * (-4 - b[1]) * (a[2] - -5) * (-6 - b[2]) for a in lefts for b in rights if a[3] >= b[3])",
        {"lefts": lefts, "rights": rights},
        sum((a[0] - -1) * (-2 - b[0]) * (a[1] - -3) * (-4 - b[1]) * (a[2] - -5) * (-6 - b[2])
            for a in lefts for b in rights if a[3] >= b[3]),
    )

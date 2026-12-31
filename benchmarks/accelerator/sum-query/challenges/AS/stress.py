"""Eight small sums in which physical row multiplicity affects the result."""


def cases():
    sale = (7, 3, 40, 5)
    ledger = (sale, (7, -3, 40, -5), tuple(list(sale)), sale)
    yield (
        "receipts",
        "sum(entry[1] * entry[2] - entry[3] for entry in ledger)",
        {"ledger": ledger},
        sum(entry[1] * entry[2] - entry[3] for entry in ledger),
    )

    batches = ((1, 2, 4, 8),) * 4
    lots = ((16, 0, 1, 2),) * 4
    docks = ((3, 1, 0, 0),) * 4
    vans = ((2, 4, 6, 8),) * 2
    routes = ((21, -1, 0, 0),) * 2
    crews = ((2, 0, 3, 1),) * 2
    days = ((1, 0, 6, 7),) * 2
    slots = ((9, 12, 0, 0),) * 2
    yield (
        "constant",
        "sum(-3 for batch in batches for lot in lots for dock in docks for van in vans for route in routes for crew in crews for day in days for slot in slots)",
        {"batches": batches, "lots": lots, "docks": docks, "vans": vans,
         "routes": routes, "crews": crews, "days": days, "slots": slots},
        sum(-3 for batch in batches for lot in lots for dock in docks for van in vans
            for route in routes for crew in crews for day in days for slot in slots),
    )

    units = ((4, 2, 0, 0), (5, -1, 0, 0), (4, 2, 0, 0), (4, -1, 0, 0), (4, 2, 0, 0))
    prices = ((10, 1, 4, 0), (7, 1, 5, 0), (10, 1, 4, 0), (-4, 1, 4, 0), (7, 1, 5, 0))
    yield (
        "matches",
        "sum(unit[1] * price[0] for unit in units for price in prices if price[2] == unit[0])",
        {"units": units, "prices": prices},
        sum(unit[1] * price[0] for unit in units for price in prices if price[2] == unit[0]),
    )

    visits = ((5, 10, 0, 0), (8, 6, 0, 0), (5, 10, 0, 0))
    starts = ((3, 0, 2, 0), (5, 0, 4, 0), (5, 0, 4, 0), (3, 0, 2, 0), (8, 0, 1, 0))
    ends = ((0, 5, 0, 3), (0, 8, 0, -1)) * 2
    yield (
        "bounds",
        "sum((visit[1] - opening[2]) * closing[3] for visit in visits for opening in starts if opening[0] < visit[0] for closing in ends if visit[0] <= closing[1])",
        {"visits": visits, "starts": starts, "ends": ends},
        sum((visit[1] - opening[2]) * closing[3]
            for visit in visits
            for opening in starts if opening[0] < visit[0]
            for closing in ends if visit[0] <= closing[1]),
    )

    loads = ((0, 4, 2, 0),) * 3 + ((0, 5, -1, 0),) * 2 + ((0, 7, 12, 0),)
    bids = ((0, 7, 0, 4),) * 2 + ((0, -5, 0, 5),) * 3 + ((0, 1, 0, 6),)
    yield (
        "exclude",
        "sum(bid[1] * load[2] for load in loads for bid in bids if load[1] != bid[3])",
        {"loads": loads, "bids": bids},
        sum(bid[1] * load[2] for load in loads for bid in bids if load[1] != bid[3]),
    )

    leads = ((5, 4, 0, 0), (5, 4, 0, 0), (-1, 2, 0, 0))
    stages = ((2, 0, 2, 10),) * 3 + ((4, 0, 4, 10),) * 2 + ((5, 0, 0, 10),)
    finals = ((0, 2, 0, 9),) * 2 + ((0, 4, 0, 3),) * 2 + ((0, 5, 0, -2),)
    yield (
        "chain",
        "sum((lead[0] - last[3]) * (lead[0] - last[3]) for lead in leads for stage in stages if lead[1] >= stage[2] for last in finals if last[1] > stage[0])",
        {"leads": leads, "stages": stages, "finals": finals},
        sum((lead[0] - last[3]) * (lead[0] - last[3])
            for lead in leads
            for stage in stages if lead[1] >= stage[2]
            for last in finals if last[1] > stage[0]),
    )

    lines = ((7, 8, 0, 0),) * 2 + ((9, -3, 0, 0),)
    weights = ((0, 3, 7, 0),) + ((0, 4, 9, 0),) * 4
    shifts = ((0, 1, 0, 0), (0, -3, 0, 0), (0, 1, 0, 0))
    yield (
        "balance",
        "sum(line[1] * weight[1] * shift[1] for line in lines for weight in weights if weight[2] == line[0] for shift in shifts)",
        {"lines": lines, "weights": weights, "shifts": shifts},
        sum(line[1] * weight[1] * shift[1]
            for line in lines for weight in weights if weight[2] == line[0]
            for shift in shifts),
    )

    m = 1_000_000
    samples = ((m, 2, 0, 0),) * 3 + ((-m, 2, 0, 0),)
    baselines = ((-m, 2, 0, 0),) * 2 + ((m, 7, 0, 0),)
    gains = ((0, m, 0, 8), (0, -1, 0, 8)) * 2
    steps = ((3, 0, 8, 0),) * 3 + ((1, 0, 8, 0),)
    yield (
        "polynomial",
        "sum((sample[0] - base[0]) * (sample[0] - base[0]) * (gain[1] + 1) * (gain[1] + 1) * (step[0] - 1) * (step[0] - 1) for sample in samples for base in baselines if base[1] == sample[1] for gain in gains for step in steps if step[2] == gain[3])",
        {"samples": samples, "baselines": baselines, "gains": gains, "steps": steps},
        sum((sample[0] - base[0]) * (sample[0] - base[0])
            * (gain[1] + 1) * (gain[1] + 1) * (step[0] - 1) * (step[0] - 1)
            for sample in samples for base in baselines if base[1] == sample[1]
            for gain in gains for step in steps if step[2] == gain[3]),
    )

"""Exact sums where an unused independent choice changes the multiplicity."""


def cases():
    blank = (0, 0, 0, 0)
    depots = ((3, 1, 0, 0), (5, 1, 0, 0))
    shifts = (blank,) * 3
    lanes = (blank,) * 5
    yield (
        "flatfee",
        "sum(-7 for depot in depots for shift in shifts for lane in lanes)",
        {"depots": depots, "shifts": shifts, "lanes": lanes},
        sum(-7 for depot in depots for shift in shifts for lane in lanes),
    )

    audits = (blank,) * 4
    deliveries = ((2, 9, 3, 1), (7, 2, 9, 3), (2, 9, 3, 1))
    yield (
        "observers",
        "sum(delivery[1] - delivery[2] for audit in audits for delivery in deliveries)",
        {"audits": audits, "deliveries": deliveries},
        sum(delivery[1] - delivery[2] for audit in audits for delivery in deliveries),
    )

    shipments = ((1, 2, 4, 0), (2, -1, -3, 0), (3, 7, 8, 0))
    dates = ((8, 0, 0, 0), (8, 0, 0, 0), (9, 0, 0, 0))
    prices = ((2, 0, 0, 6), (2, 0, 0, -1), (-1, 0, 0, 2))
    yield (
        "inbetween",
        "sum(ship[2] * rate[3] for ship in shipments for day in dates for rate in prices if rate[0] == ship[1])",
        {"shipments": shipments, "dates": dates, "prices": prices},
        sum(ship[2] * rate[3] for ship in shipments for day in dates
            for rate in prices if rate[0] == ship[1]),
    )

    bids = ((2, 5, 0, 0), (-1, 3, 0, 0))
    limits = ((0, 0, 0, 3), (0, 0, 0, 5), (0, 0, 0, 2))
    clerks = ((4, 0, 0, 0), (6, 0, 0, 0))
    runs = (blank,) * 4
    yield (
        "suffix",
        "sum((bid[1] - bound[3] + 1) * bid[0] for bid in bids for bound in limits if bid[1] > bound[3] for clerk in clerks for run in runs)",
        {"bids": bids, "limits": limits, "clerks": clerks, "runs": runs},
        sum((bid[1] - bound[3] + 1) * bid[0] for bid in bids
            for bound in limits if bid[1] > bound[3] for clerk in clerks for run in runs),
    )

    debits = ((3, 7, 0, 0),)
    reviews = ()
    factors = ((8, 4, 0, 0),)
    yield (
        "voidrun",
        "sum(debit[0] * factor[1] + 9 for debit in debits for review in reviews for factor in factors if debit[1] <= factor[0])",
        {"debits": debits, "reviews": reviews, "factors": factors},
        sum(debit[0] * factor[1] + 9 for debit in debits for review in reviews
            for factor in factors if debit[1] <= factor[0]),
    )

    inventory = ((3, 5, 0, 0), (-2, 1, 0, 0))
    shifts = ((0, 0, 2, 0), (0, 0, 5, 0), (0, 0, 20, 0))
    roster = ((0, 2, 0, 0), (0, 5, 0, 0), (0, 5, 0, 0))
    audits = (blank,) * 2
    yield (
        "staffed",
        "sum(item[0] * item[1] for item in inventory for shift in shifts for staff in roster if staff[1] >= shift[2] for audit in audits)",
        {"inventory": inventory, "shifts": shifts, "roster": roster, "audits": audits},
        sum(item[0] * item[1] for item in inventory for shift in shifts
            for staff in roster if staff[1] >= shift[2] for audit in audits),
    )

    ledger = ((0, 0, 4, 6), (0, 0, -2, 7))
    vouchers = ((0, -9, 0, 0), (0, 6, 0, 0), blank, blank, (0, -2, 7, 0))
    routes = (blank,) * 3
    yield (
        "rebate",
        "sum((price[2] + voucher[1]) * price[3] - voucher[1] * price[3] for price in ledger for voucher in vouchers for route in routes)",
        {"ledger": ledger, "vouchers": vouchers, "routes": routes},
        sum((price[2] + voucher[1]) * price[3] - voucher[1] * price[3]
            for price in ledger for voucher in vouchers for route in routes),
    )

    loads = ((0, 0, 3, -2), (0, 0, 1000000, -1))
    offices = crews = bands = days = loads
    levels = steps = samples = (blank,) * 4
    yield (
        "wide",
        "sum((load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3]) for office in offices for load in loads for crew in crews for band in bands for day in days for level in levels for step in steps for sample in samples)",
        {"offices": offices, "loads": loads, "crews": crews, "bands": bands,
         "days": days, "levels": levels, "steps": steps, "samples": samples},
        sum((load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3]) *
            (load[2] + load[3]) * (load[2] + load[3]) * (load[2] + load[3])
            for office in offices for load in loads for crew in crews for band in bands
            for day in days for level in levels for step in steps for sample in samples),
    )

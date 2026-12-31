"""Exact totals for thresholds with ties on both sides of a join."""


def cases():
    auctions = ((1, 0, 30, 0),)
    bids = ((30, 50, 0, 0), (29, 8, 0, 0), (30, 50, 0, 0),
            (5, -3, 0, 0), (31, 13, 0, 0))
    yield (
        "cutoff",
        "sum(bid[1] for auction in auctions for bid in bids if bid[0] < auction[2])",
        {"auctions": auctions, "bids": bids},
        sum(bid[1] for auction in auctions for bid in bids if bid[0] < auction[2]),
    )

    plans = ((2, 1, 0, 10), (3, 2, 0, 15))
    sales = ((7, 10, 5, 0), (8, 15, 8, 0), (9, 16, -2, 0))
    yield (
        "minimum",
        "sum((sale[2] - plan[1]) * plan[0] for plan in plans for sale in sales if plan[3] < sale[1])",
        {"plans": plans, "sales": sales},
        sum((sale[2] - plan[1]) * plan[0] for plan in plans for sale in sales if plan[3] < sale[1]),
    )

    bounds = ((-4, 0, 0, 0), (-2, 0, 0, 0))
    samples = ((0, -2, -5, 0), (0, -5, -3, 0), (0, -4, 2, 0))
    yield (
        "cold",
        "sum(sample[2] * sample[2] for bound in bounds for sample in samples if bound[0] > sample[1])",
        {"bounds": bounds, "samples": samples},
        sum(sample[2] * sample[2] for bound in bounds for sample in samples if bound[0] > sample[1]),
    )

    stops = ((0, 0, 1000000, 0),) * 2
    scans = ((0, 0, 0, 1000000), (0, 0, 0, 999999), (0, 0, 0, 1000000))
    yield (
        "overtime",
        "sum(-6 for stop in stops for scan in scans if scan[3] > stop[2])",
        {"stops": stops, "scans": scans},
        sum(-6 for stop in stops for scan in scans if scan[3] > stop[2]),
    )

    events = ((5, 2, 0, 0), (7, -1, 0, 0))
    starts = ((4, 0, 1, 0), (5, 0, 3, 0), (7, 0, 4, 0))
    ends = ((5, 0, 8, 0), (7, 0, 10, 0))
    yield (
        "window",
        "sum(event[1] * (end[2] - start[2]) for event in events for start in starts if start[0] < event[0] for end in ends if end[0] >= event[0])",
        {"events": events, "starts": starts, "ends": ends},
        sum(event[1] * (end[2] - start[2]) for event in events
            for start in starts if start[0] < event[0] for end in ends if end[0] >= event[0]),
    )

    jobs = ((-2, 1, 0, 0), (3, 2, 0, 0))
    runs = ((1, 4, 9, 0), (2, 6, 9, 0), (2, 4, 6, 0))
    audits = ((0, 9, 0, 30), (0, 6, 0, 2), (0, 3, 0, -1))
    yield (
        "audit",
        "sum(job[0] * (run[1] + audit[3]) for job in jobs for run in runs if job[1] == run[0] for audit in audits if run[2] > audit[1])",
        {"jobs": jobs, "runs": runs, "audits": audits},
        sum(job[0] * (run[1] + audit[3]) for job in jobs
            for run in runs if job[1] == run[0] for audit in audits if run[2] > audit[1]),
    )

    tiers = ((3, 0, 3, 0),)
    adjustments = ((-1, 0, 0, 0), (1, 0, 0, 0), (0, 0, 0, 0))
    payouts = ((2, 0, 0, 5), (-2, 0, 0, 5), (4, 0, 0, 3))
    yield (
        "offset",
        "sum((payout[0] + adjustment[0]) * (tier[2] - 1) for tier in tiers for adjustment in adjustments for payout in payouts if payout[3] > tier[0])",
        {"tiers": tiers, "adjustments": adjustments, "payouts": payouts},
        sum((payout[0] + adjustment[0]) * (tier[2] - 1) for tier in tiers
            for adjustment in adjustments for payout in payouts if payout[3] > tier[0]),
    )

    arrivals = ((0, 2, 0, 0), (1, -1, 0, 0))
    transfers = ((0, 3, 0, 0), (1, 4, 0, 0), (2, 5, 0, 0))
    departures = ((1, 6, 0, 0), (2, 7, 0, 0), (3, 8, 0, 0))
    yield (
        "sequence",
        "sum((out[1] - hop[1]) * entry[1] for entry in arrivals for hop in transfers if hop[0] > entry[0] for out in departures if hop[0] < out[0])",
        {"arrivals": arrivals, "transfers": transfers, "departures": departures},
        sum((out[1] - hop[1]) * entry[1] for entry in arrivals
            for hop in transfers if hop[0] > entry[0] for out in departures if hop[0] < out[0]),
    )

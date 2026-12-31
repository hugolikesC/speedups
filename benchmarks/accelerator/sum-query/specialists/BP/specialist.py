"""Aggregate installation bids and sweep distinct lighting levels."""


def solve(data):
    rooms = data["rooms"]
    panels = data["panels"]
    bids = data["bids"]
    if not (rooms and panels and bids):
        return 0

    by_mount = {}
    lookup = by_mount.get
    for mount, fee, minutes, rate in bids:
        n, visits, labor = lookup(mount, (0, 0, 0))
        by_mount[mount] = n + 1, visits + fee, labor + minutes * rate

    # One record per output level, accounting for all matching physical bids.
    offers = {}
    at_level = offers.get
    for lumens, watts, price, mount in panels:
        match = lookup(mount)
        if match is None:
            continue
        n, visits, labor = match
        k, fees, purchase, power = at_level(lumens, (0, 0, 0, 0))
        offers[lumens] = (k + n, fees + visits,
                          purchase + n * price + labor, power + n * watts)
    if not offers:
        return 0

    # Even the brightest compatible panel must improve on the current output.
    ceiling = max(offers)
    demand = {}
    at_threshold = demand.get
    for fixtures, existing, hours, budget in rooms:
        if existing < ceiling:
            k, money, units, usage = at_threshold(existing, (0, 0, 0, 0))
            demand[existing] = (k + 1, money + budget,
                                units + fixtures, usage + fixtures * hours)

    if not demand:
        return 0
    pending = sorted(offers)
    count = fees = unit_cost = watts = 0
    cents = watt_hours = 0
    for existing in sorted(demand, reverse=True):
        while pending and pending[-1] > existing:
            n, visit, install, power = offers[pending.pop()]
            count += n
            fees += visit
            unit_cost += install
            watts += power
        k, money, units, usage = demand[existing]
        cents += count * money - k * fees - units * unit_cost
        watt_hours += usage * watts
    return 1000 * cents - 23 * watt_hours

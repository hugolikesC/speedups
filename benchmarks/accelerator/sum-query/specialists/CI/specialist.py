"""Exact contribution over eligible booking, departure and stack triples."""

from bisect import bisect_right


def solve(data):
    bookings = data["bookings"]
    departures = data["departures"]
    stacks = data["stacks"]
    if not bookings or not departures or not stacks:
        return 0

    # Count all physical bookings on a route, including zero net receipts.
    routes = {}
    find_route = routes.get
    for _, route, rental, collection in bookings:
        item = find_route(route)
        if item is None:
            routes[route] = [1, 24 * rental - collection]
        else:
            item[0] += 1
            item[1] += 24 * rental - collection

    # A trip contributes one booking-trip pair per matching booking.
    by_time = {}
    find_time = by_time.get
    for route, cutoff, freight, _ in departures:
        item = find_route(route)
        if item is None:
            continue
        number, net = item
        item = find_time(cutoff)
        if item is None:
            by_time[cutoff] = [number, net - number * freight]
        else:
            item[0] += number
            item[1] += net - number * freight
    if not by_time:
        return 0

    times = sorted(by_time)
    latest = times[-1]
    if len(times) == 1:
        pairs, net = by_time[latest]
        return sum(net - pairs * (24 * wash + (latest - ready) * rate)
                   for ready, wash, rate, _ in stacks if ready < latest)

    # The suffix at each cutoff includes that cutoff and every later one.
    suffix = []
    pairs = receipts = minutes = 0
    for cutoff in reversed(times):
        number, net = by_time[cutoff]
        pairs += number
        receipts += net
        minutes += number * cutoff
        suffix.append((receipts, pairs, minutes))
    suffix.reverse()

    coefficients = {}
    lookup = coefficients.get
    total = 0
    for ready, wash, rate, _ in stacks:
        if ready >= latest:
            continue
        factors = lookup(ready)
        if factors is None:
            receipts, pairs, minutes = suffix[bisect_right(times, ready)]
            factors = coefficients[ready] = receipts, 24 * pairs, minutes - ready * pairs
        income, wash_units, held_minutes = factors
        total += income - wash_units * wash - held_minutes * rate
    return total

"""Exact net rail charges for one batch of parties, legs and fares."""


def solve(data):
    parties = data["parties"]
    legs = data["legs"]
    fares = data["fares"]
    if not parties or not legs or not fares:
        return 0

    # A single leg needs only two filtered sums and no dictionaries.
    if len(legs) == 1:
        code, outing, journeys, seat = legs[0]
        if not journeys:
            return 0
        adult = child = bike = 0
        for key, a, c, b in fares:
            if key == code:
                adult += a + seat
                child += c + seat
                bike += b
        if not (adult or child or bike):
            return 0
        adults = children = bikes = 0
        for key, a, c, b in parties:
            if key == outing:
                adults += a
                children += c
                bikes += b
        return journeys * (adults * adult + children * child + bikes * bike)

    # With unique codes the original rows already contain all three sums.
    rates = {row[0]: row for row in fares}
    repeated = len(rates) != len(fares)
    if repeated:
        # Replace the first field with the number of matching fares.
        rates.clear()
        find = rates.get
        for code, a, c, b in fares:
            price = find(code)
            if price is None:
                rates[code] = [1, a, c, b]
            else:
                price[0] += 1
                price[1] += a
                price[2] += c
                price[3] += b

    # Build buckets on the smaller side of the outing join.
    if len(legs) < len(parties):
        totals = {leg[1]: [0, 0, 0] for leg in legs if leg[0] in rates and leg[2]}
        if not totals:
            return 0
        lookup = totals.get
        for outing, a, c, b in parties:
            group = lookup(outing)
            if group is not None:
                group[0] += a
                group[1] += c
                group[2] += b
    else:
        totals = {}
        lookup = totals.get
        for outing, a, c, b in parties:
            group = lookup(outing)
            if group is None:
                totals[outing] = [a, c, b]
            else:
                group[0] += a
                group[1] += c
                group[2] += b

    find = rates.get
    result = 0
    for code, outing, journeys, seat in legs:
        group = lookup(outing)
        if group is None:
            continue
        price = find(code)
        if price is None:
            continue
        count, adult, child, bike = price
        if repeated:
            seat *= count
        a, c, b = group
        result += journeys * (a * (adult + seat) + c * (child + seat) + b * bike)
    return result

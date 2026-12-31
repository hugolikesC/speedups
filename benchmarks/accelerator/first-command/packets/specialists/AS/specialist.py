"""One-shot calculations for the wholesale bakery dispatch workload."""


def _stock(state, schedule, days):
    if not days:
        return state
    pool = sum(state)
    period = len(schedule)
    # An age k slot holds the issue from day days-k, or the original
    # age k-days slot if that day precedes the start of this schedule.
    a = schedule[(days - 1) % period][1][-1]
    if len(state) == 2:
        return pool - a, a
    b = schedule[(days - 2) % period][1][-1] if days >= 2 else state[1]
    if len(state) == 3:
        return pool - a - b, a, b
    c = schedule[(days - 3) % period][1][-1] if days >= 3 else state[3 - days]
    if len(state) == 4:
        return pool - a - b - c, a, b, c
    d = schedule[(days - 4) % period][1][-1] if days >= 4 else state[4 - days]
    return pool - a - b - c - d, a, b, c, d


def _round(nxt, cost, queries):
    size = len(nxt)
    if len(queries) == 1 and queries[0][1] <= 2 * size:
        site, hops = queries[0]
        value = 0
        for _ in range(hops):
            value += cost[site]
            site = nxt[site]
        return ((site, value),)

    # The depot cycle uses consecutive site IDs in an arbitrary order.
    position = [0] * size
    route = [0] * size
    prefix = [0] * size
    site = period = lap = 0
    while True:
        position[site] = period
        route[period] = site
        prefix[period] = lap
        period += 1
        lap += cost[site]
        site = nxt[site]
        if site == 0:
            break

    answers = []
    for site, hops in queries:
        extra = 0
        if site >= period:
            # A loading bay is off the cycle until the first departure.
            if not hops:
                answers.append((site, 0))
                continue
            extra = cost[site]
            site = nxt[site]
            hops -= 1
        start = position[site]
        turns, end = divmod(start + hops, period)
        answers.append((route[end], extra + turns * lap + prefix[end] - prefix[start]))
    return tuple(answers)


def solve(jobs):
    """Return the results in input order for the four fixed dispatch forms."""
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            packs = data["packs"]
            base = packs[0][0]
            mass = 0
            for code, full, loose, wrap in data["orders"]:
                _, units, grams, tare = packs[code - base]
                mass += (full * units + loose) * grams + full * tare + wrap
            results.append(mass)
        elif kind == "ranges":
            n = data["n"]
            trays = data["trays"]
            # Sum the constant and linear leg times separately. Both
            # contributions share n*(n+1)/24 after summing over stops.
            fixed = 4 * data["drive"] * (3 * trays + 2 * n - 2)
            slope = data["drift"] * (n - 1) * (4 * trays + 3 * n - 2)
            results.append(n * (n + 1) * (fixed + slope) // 24)
        elif kind == "step":
            results.append(_stock(*data))
        else:
            results.append(_round(*data))
    return tuple(results)

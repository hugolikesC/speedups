"""Forecast seconds over or under a municipal bin collection allowance."""


def generate(seed, n, m, horizon):
    # Fixed integer draws use the same state transition for every bound.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    def stop_cost(compact):
        bins = 1 + draw(3 if compact else 2)
        lifting = bins * (23 + draw(12))
        driving = 12 + draw(25) if compact else 35 + draw(55)
        access = 60 + draw(121) if draw(24) == 0 else 0
        return 16 + lifting + driving + access - 120

    nxt = [0] * n
    cost = [0] * n
    dispatches = []
    recoveries = []
    base = 0
    while base < n:
        size = min(n - base, 80 + draw(80) + draw(56))
        end = base + size
        regular_end = end - size * (4 + draw(10)) // 100
        compact_share = 25 + draw(56)
        reverse = draw(2)
        route = []
        joins = []
        first = base

        # Addresses increase along each street. The truck turns back on
        # the next street, keeping the driven route distinct from the IDs.
        while first < regular_end:
            compact = draw(100) < compact_share
            last = min(regular_end, first + 4 + draw(12 if compact else 6))
            street = list(range(first, last))
            if reverse:
                street.reverse()
            reverse = not reverse
            joins.append(street[0])
            route.extend(street)
            for stop in street:
                cost[stop] = stop_cost(compact)
            cost[street[-1]] += 9 + draw(20)
            first = last

        dispatches.append(route[0])
        for here, there in zip(route, route[1:]):
            nxt[here] = there
        nxt[route[-1]] = route[0]
        cost[route[-1]] += 600 + draw(901)

        # A missed lane leads to a street entrance or an already scheduled
        # recovery lane. No ordinary round revisits a missed lane.
        while first < end:
            last = min(end, first + 1 + draw(5))
            rejoin = joins[draw(len(joins))]
            compact = draw(100) < compact_share
            for stop in range(first, last):
                nxt[stop] = stop + 1 if stop + 1 < last else rejoin
                cost[stop] = stop_cost(compact)
            cost[last - 1] += 30 + draw(61)
            recoveries.append(first)
            joins.append(first)
            first = last
        base = end

    low = horizon // 2
    queries = []
    for i in range(m):
        mode = draw(10)
        if mode < 5:
            start = dispatches[draw(len(dispatches))]
        elif mode < 7 and recoveries:
            start = recoveries[draw(len(recoveries))]
        else:
            start = draw(n)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    results = []
    for stop, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[stop]
            stop = nxt[stop]
        results.append((stop, seconds))
    return tuple(results)

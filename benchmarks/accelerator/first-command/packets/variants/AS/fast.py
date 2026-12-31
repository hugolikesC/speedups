"""Dispatch calculations for the bakery's four fixed job forms."""


def _inventory(state, schedule, days):
    slots = len(state) - 1
    period = len(schedule)
    if days < slots:
        # At most three mornings still retain some original batches.
        for day in range(days):
            issued = schedule[day % period][1][-1]
            state = (state[0] + state[-1] - issued, issued) + state[1:-1]
        return state

    # The pool is conserved. A single remainder locates the newest batch.
    i = (days - 1) % period
    a = schedule[i][1][-1]
    clean = sum(state) - a
    if slots == 1:
        return clean, a
    b = schedule[i - 1][1][-1]
    if slots == 2:
        return clean - b, a, b
    c = a if period <= 2 else schedule[i - 2][1][-1]
    if slots == 3:
        return clean - b - c, a, b, c
    d = b if period <= 2 else schedule[i - 3][1][-1]
    return clean - b - c - d, a, b, c, d


def _trips(edge, cost, queries):
    size = len(edge)
    replies = []
    if len(queries) <= 3:
        # Only route IDs appear as successors. Sum full laps lazily.
        length = 0
        for start, hops in queries:
            value = 0
            if hops >= size:
                if not length:
                    length = max(edge) + 1
                    lap = sum(cost[:length])
                if start >= length:
                    value = cost[start]
                    start = edge[start]
                    hops -= 1
                laps, hops = divmod(hops, length)
                value += lap * laps
            for _ in range(hops):
                value += cost[start]
                start = edge[start]
            replies.append((start, value))
        return tuple(replies)

    # Store distance from the depot by site and both directions of the route.
    rank = [0] * size
    order = [0] * size
    price = [0] * size
    length, lap, site = 1, cost[0], edge[0]
    while site:
        rank[site] = length
        price[site] = lap
        order[length] = site
        lap += cost[site]
        site = edge[site]
        length += 1
    for start, hops in queries:
        if not hops:
            replies.append((start, 0))
            continue
        # Every first departure reaches the cycle, including from a bay.
        first = edge[start]
        laps, stop = divmod(rank[first] + hops - 1, length)
        end = order[stop]
        replies.append((end, cost[start] + laps * lap + price[end] - price[first]))
    return tuple(replies)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "walk":
            answers.append(_trips(*data))
        elif kind == "step":
            answers.append(_inventory(*data))
        elif kind == "ranges":
            n, first = data["n"], data["trays"]
            last = first + n - 1
            weight = first + 2 * last
            # Sum (first+i)(i+1)(drive+i*drift/2) with n(n+1)/24 factored out.
            scaled = 4 * weight * data["drive"] + (weight + last + 1) * (n - 1) * data["drift"]
            answers.append(n * (n + 1) * scaled // 24)
        else:
            packs = data["packs"]
            offset = packs[0][0]
            total = 0
            for code, trays, units, wrap in data["orders"]:
                _, capacity, grams, tare = packs[code - offset]
                total += trays * (capacity * grams + tare) + units * grams + wrap
            answers.append(total)
    return tuple(answers)

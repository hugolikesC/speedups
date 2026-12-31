"""One-pass specialist for the festival planning batch."""


def _rope(data):
    initial, schedule, ticks = data
    if not ticks:
        return initial
    east, north, span, rope = initial
    first = schedule[0]
    # Each period covers two traversals and two turns. A partial period
    # can include both traversals but at most the first turn.
    periods, tail = divmod(ticks, len(schedule))
    turn = 1 if first[1][4] else 2
    rows = 2 * periods + (tail > 0) + (tail > turn)
    rises = 2 * periods + (tail >= turn)
    vertical = rises * schedule[-1][1][4]
    growth = schedule[-1][2][4]

    # Each consecutive pair moves one growth increment back. An odd
    # final traversal adds the current width in the original direction.
    drift = (rows // 2) * growth
    east += first[0][2] * (span + drift if rows & 1 else -drift)
    rope += vertical + rows * (2 * span + (rows - 1) * growth) // 2
    return east, north + vertical, span + rises * growth, rope


def _walk(data):
    nxt, cost, queries = data
    if not queries:
        return ()
    if len(queries) == 1 and queries[0][1] <= len(nxt):
        node, steps = queries[0]
        total = 0
        for _ in range(steps):
            total += cost[node]
            node = nxt[node]
        return ((node, total),)

    # All entrances reach one loop. Index the first route, retaining
    # the entrance path too, and charge each edge at its departure.
    index = [-1] * len(nxt)
    route = []
    prefix = []
    total = 0
    node = queries[0][0]
    while index[node] < 0:
        index[node] = len(route)
        route.append(node)
        prefix.append(total)
        total += cost[node]
        node = nxt[node]
    base = index[node]
    end = len(route)
    length = end - base
    lap = total - prefix[base]

    answers = []
    for node, steps in queries:
        elapsed = 0
        while index[node] < 0 and steps:
            elapsed += cost[node]
            node = nxt[node]
            steps -= 1
        if steps:
            start = index[node]
            stop = start + steps
            if stop >= end:
                laps, remainder = divmod(stop - base, length)
                elapsed += laps * lap
                stop = base + remainder
            elapsed += prefix[stop] - prefix[start]
            node = route[stop]
        answers.append((node, elapsed))
    return tuple(answers)


def solve(jobs):
    output = []
    for kind, _, data in jobs:
        if kind == "sum":
            quotes = data["quotes"]
            total = 0
            for material, width, length, edge in data["plots"]:
                _, area_price, edge_price, fee = quotes[material]
                total += width * length * area_price + edge * edge_price + fee
            output.append(total)
        elif kind == "ranges":
            n = data["n"]
            unit = 2 * data["depth"] + data["frontage"]
            output.append(n * (n + 1) * (3 * data["lead"] + (n - 1) * unit) // 6)
        elif kind == "step":
            output.append(_rope(data))
        elif kind == "walk":
            output.append(_walk(data))
        else:
            raise ValueError("unknown festival job")
    return tuple(output)

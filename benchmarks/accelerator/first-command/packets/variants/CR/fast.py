"""Batch calculations for the fixed parcel collection reports."""


def _stock(state, plan, days):
    if not days:
        return state
    period = len(plan)
    rounds, tail = divmod(days, period)
    size = len(state)
    total = sum(state)
    for i, rows in enumerate(plan):
        change = rows[0][-1] + rows[1][-1]
        if size > 2:
            change += rows[2][-1]
        if size > 3:
            change += rows[3][-1]
        if size > 4:
            change += rows[4][-1]
        total += change * (rounds + (i < tail))

    # Read each surviving cohort along its diagonal of daily offsets.
    last = plan[tail - 1]
    a = last[0][-1]
    if size == 2:
        return a, total - a
    prev = plan[(tail - 2) % period]
    b = last[1][-1] + (prev[0][-1] if days >= 2 else state[0])
    if size == 3:
        return a, b, total - a - b
    older = plan[(tail - 3) % period]
    c = last[2][-1] + (prev[1][-1] if days >= 2 else 0)
    c += older[0][-1] if days >= 3 else state[2 - days]
    if size == 4:
        return a, b, c, total - a - b - c
    d = last[3][-1] + (prev[2][-1] if days >= 2 else 0)
    d += older[1][-1] if days >= 3 else 0
    d += plan[(tail - 4) % period][0][-1] if days >= 4 else state[3 - days]
    return a, b, c, d, total - a - b - c - d


def _route(nxt, cost, queries):
    n = len(nxt)
    order = [0] * n
    prefix = [0] * n
    site = clock = 0
    for i in range(n):
        order[i] = site
        prefix[i] = clock
        clock += cost[site]
        site = nxt[site]
    rank = order.index
    entry = rank(site)
    length, lap = n - entry, clock - prefix[entry]
    answers = []
    for start, ticks in queries:
        i = rank(start)
        j = i + ticks
        wraps = 0
        if j >= n:
            wraps = (j - entry) // length
            j -= wraps * length
        answers.append((order[j], prefix[j] - prefix[i] + wraps * lap))
    return tuple(answers)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "sum":
            prices = data["prices"]
            base = prices[0][0]
            amount = 0
            for zone, banks, regular, bulky in data["visits"]:
                _, fixed, small, large = prices[zone - base]
                amount += fixed * banks + small * regular + large * bulky
            results.append(amount)
        elif kind == "ranges":
            n = data["n"]
            scale = 4 * data["callout"] + (n - 1) * (2 * data["storage"] + data["courier"])
            results.append(n * (n + 1) * (n + 2) * scale // 24)
        elif kind == "step":
            results.append(_stock(*data))
        elif kind == "walk":
            results.append(_route(*data))
        else:
            raise ValueError(kind)
    return tuple(results)

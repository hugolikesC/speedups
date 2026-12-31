"""Batch calculations for the generated flower market jobs."""


def _rental(state, schedule, ticks):
    stock, out, busy, back, cash = state
    units = stock + out + busy + back
    period = len(schedule)
    # From day three, each phase sees the same three previous dispatches.
    for day in range(min(ticks, 3 + period)):
        shift = schedule[day % period]
        fee = shift[4]
        change = fee[1] * out + fee[3] * back + fee[5]
        if day >= 3:
            change *= 1 + (ticks - 1 - day) // period
        cash += change
        out, busy, back = shift[1][5], out, busy
    if ticks > 3 + period:
        out = schedule[(ticks - 1) % period][1][5]
        busy = schedule[(ticks - 2) % period][1][5]
        back = schedule[(ticks - 3) % period][1][5]
    return units - out - busy - back, out, busy, back, cash


def _routes(nxt, cost, queries):
    replies = []
    for pos, steps in queries:
        total = 0
        if steps > 10:
            # One hop clears any feeder. Every circuit has 4, 6, 8 or 10 stops.
            total = cost[pos]
            pos = nxt[pos]
            a = nxt[pos]
            b = nxt[a]
            c = nxt[b]
            lap = cost[pos] + cost[a] + cost[b] + cost[c]
            cursor = nxt[c]
            length = 4
            while cursor != pos:
                other = nxt[cursor]
                lap += cost[cursor] + cost[other]
                cursor = nxt[other]
                length += 2
            turns, steps = divmod(steps - 1, length)
            total += turns * lap
        while steps >= 2:
            other = nxt[pos]
            total += cost[pos] + cost[other]
            pos = nxt[other]
            steps -= 2
        if steps:
            total += cost[pos]
            pos = nxt[pos]
        replies.append((pos, total))
    return tuple(replies)


def solve(jobs):
    results = []
    for kind, _, data in jobs:
        if kind == "walk":
            value = _routes(*data)
        elif kind == "step":
            value = _rental(*data)
        elif kind == "sum":
            tiers = data["rebates"]
            value = 0
            for size, a, b, c in data["orders"]:
                end = size + 1
                for threshold, x, y, z in tiers:
                    if threshold >= end:
                        break
                    value += (end - threshold) * (a * x + b * y + c * z)
        elif kind == "ranges":
            n = data["n"]
            triples = n * (n - 1) * (n - 2) // 6
            value = triples * (data["wrap"] + 3 * data["stems"] * data["base"])
            value += triples * 3 * (n - 1) * data["stems"] * data["gap"] // 2
        else:
            raise ValueError(kind)
        results.append(value)
    return tuple(results)

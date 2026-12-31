"""Exact reports for the flower market cooperative."""


def _rebates(orders, tiers):
    total = 0
    if len(tiers) <= 3 or len(orders) <= 6:
        # With few rows, stop at the first ineligible tier and avoid a sort.
        for crates, small, medium, large in orders:
            for first, x, y, z in tiers:
                if first > crates:
                    break
                total += (crates - first + 1) * (small * x + medium * y + large * z)
        return total

    # For each size maintain the slope and the excluded crates' value.
    a = b = c = u = v = w = 0
    index = 0
    limit = len(tiers)
    for crates, small, medium, large in sorted(orders):
        while index < limit and tiers[index][0] <= crates:
            first, x, y, z = tiers[index]
            skip = first - 1
            a += x
            b += y
            c += z
            u += skip * x
            v += skip * y
            w += skip * z
            index += 1
        total += (small * (crates * a - u) + medium * (crates * b - v)
                  + large * (crates * c - w))
    return total


def _rental(state, schedule, ticks):
    stock, sent, in_use, back, cash = state
    buckets = stock + sent + in_use + back
    period = len(schedule)

    # Three shifts displace all the opening cohorts.
    for t in range(min(ticks, 3)):
        shift = schedule[t % period]
        fees = shift[4]
        cash += fees[1] * sent + fees[3] * back + fees[5]
        sent, in_use, back = shift[1][5], sent, in_use

    if ticks > 3:
        cycles, tail = divmod(ticks - 3, period)
        gain = 0
        for i in range(period):
            if i == tail:
                # These cohorts recur after any number of complete cycles.
                final = sent, in_use, back
                cash += gain
                if not cycles:
                    break
            shift = schedule[(3 + i) % period]
            fees = shift[4]
            gain += fees[1] * sent + fees[3] * back + fees[5]
            sent, in_use, back = shift[1][5], sent, in_use
        sent, in_use, back = final
        cash += cycles * gain
    return buckets - sent - in_use - back, sent, in_use, back, cash


def _routes(nxt, cost, queries):
    # One departure always reaches a circuit, including from a feeder stop.
    positions = [None] * len(nxt)
    replies = []
    for start, ticks in queries:
        if not ticks:
            replies.append((start, 0))
            continue
        origin = nxt[start]
        if ticks == 1:
            replies.append((origin, cost[start]))
            continue
        entry = positions[origin]
        if entry is None:
            path = []
            prefix = [0]
            pos = origin
            net = 0
            while True:
                positions[pos] = path, prefix, len(path)
                path.append(pos)
                net += cost[pos]
                prefix.append(net)
                pos = nxt[pos]
                if pos == origin:
                    break
            offset = 0
        else:
            path, prefix, offset = entry
        laps, end = divmod(offset + ticks - 1, len(path))
        net = cost[start] + laps * prefix[-1] + prefix[end] - prefix[offset]
        replies.append((path[end], net))
    return tuple(replies)


def solve(jobs):
    answers = []
    for kind, _, data in jobs:
        if kind == "sum":
            answer = _rebates(data["orders"], data["rebates"])
        elif kind == "ranges":
            n = data["n"]
            # Each grade appears equally often among all unordered triples.
            twice = 2 * data["wrap"] + 3 * data["stems"] * (
                2 * data["base"] + data["gap"] * (n - 1))
            answer = n * (n - 1) * (n - 2) * twice // 12
        elif kind == "step":
            answer = _rental(*data)
        elif kind == "walk":
            answer = _routes(*data)
        else:
            raise ValueError(kind)
        answers.append(answer)
    return tuple(answers)

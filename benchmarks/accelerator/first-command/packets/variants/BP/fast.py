"""One-call totals for the camera rental desk and its equipment checks."""


def _rental(rigs, heads):
    total = 0
    if len(rigs) * len(heads) <= 18:
        for mass, day, fee, count in rigs:
            price = day + fee
            for limit, rate, prep, units in heads:
                if limit >= mass:
                    total += count * units * (price + rate + prep)
        return total

    # Every head admitted for a heavy rig remains eligible for lighter rigs.
    waiting = sorted(heads)
    stock = cost = 0
    for mass, day, fee, count in sorted(rigs, reverse=True):
        while waiting and waiting[-1][0] >= mass:
            _, rate, prep, units = waiting.pop()
            stock += units
            cost += units * (rate + prep)
        total += count * (stock * (day + fee) + cost)
    return total


def _cards(state, schedule, ticks):
    if not ticks:
        return state
    size, length = len(state), len(schedule)
    if ticks < size * length:
        cards = list(state)
    else:
        # Record one schedule in the original physical card order.
        writes = [0] * size
        front = 0
        for rows in schedule:
            if rows[0][0]:
                writes[front] += rows[0][-1]
            else:
                writes[front] += rows[-1][-1]
                front = (front + 1) % size

        # For 2..5 cards the only proper nontrivial orbit is a half turn.
        if front == 0:
            repeats = 1
        elif size == 4 and front == 2:
            repeats = 2
            writes = [writes[0] + writes[2], writes[1] + writes[3]] * 2
        else:
            repeats = size
            writes = [sum(writes)] * size
        laps, ticks = divmod(ticks, repeats * length)
        cards = [value + laps * gain for value, gain in zip(state, writes)]

    # At most 19 individual writes remain, even for a long trial.
    for i in range(ticks):
        rows = schedule[i % length]
        if rows[0][0]:
            cards[0] += rows[0][-1]
        else:
            cards.append(cards.pop(0) + rows[-1][-1])
    return tuple(cards)


def _tour(nxt, costs, queries):
    n = len(nxt)
    if len(queries) == 1 and queries[0][1] <= 2 * n:
        at, hops = queries[0]
        price = 0
        for _ in range(hops):
            price += costs[at]
            at = nxt[at]
        return ((at, price),)

    # The extra zero picks vertex 0 for a pure cycle.
    index = [0] * (n + 1)
    for target in nxt:
        index[target] = 1
    at = index.index(0) % n
    path = [0] * n
    price = [0] * (n + 1)
    for i in range(n):
        index[at] = i
        path[i] = at
        price[i + 1] = price[i] + costs[at]
        at = nxt[at]
    start = index[at]
    period = n - start
    lap = price[n] - price[start]
    result = []
    for at, hops in queries:
        i = index[at]
        j = i + hops
        total = -price[i]
        if j >= n:
            cycles, offset = divmod(j - start, period)
            total += cycles * lap
            j = start + offset
        result.append((path[j], total + price[j]))
    return tuple(result)


def solve(jobs):
    output = []
    for kind, _, data in jobs:
        if kind == "ranges":
            n = data["n"]
            intervals = n * (n + 1) // 2
            frames = intervals * data["lead"] + intervals * (n + 2) // 3 * data["burst"]
            value = frames * data["frame_mb"]
        elif kind == "step":
            value = _cards(*data)
        elif kind == "walk":
            value = _tour(*data)
        elif kind == "sum":
            value = _rental(data["rigs"], data["heads"])
        else:
            raise ValueError("unknown job kind")
        output.append(value)
    return tuple(output)

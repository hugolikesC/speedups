"""Forecast a shop cleaning robot's next waypoint and schedule deviation."""


def generate(seed, n, m, horizon):
    # Each draw consumes one state update, independent of the output range.
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(count):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * count) >> 64

    nxt = [0] * n
    duration = [0] * n
    entrances = []
    spots = []
    base = 0
    while base < n:
        size = min(n - base, 48 + pick(145))
        if n - base - size < 24:
            size = n - base
        side = size // 5 + pick(1 + size // 10) if size >= 8 else 0
        patrol = size - side
        if patrol < 4:
            lanes = 1
        else:
            few = max(1, patrol // 36)
            many = min(6, patrol // 4)
            lanes = 2 * (few + pick(many - few + 1))

        # Each aisle is numbered front to back. The robot sweeps alternate
        # aisles in reverse, turning at the ends of the display racks.
        width, extra = divmod(patrol, lanes)
        route = []
        low = base
        for lane in range(lanes):
            high = low + width + (lane < extra)
            aisle = range(low, high) if lane % 2 == 0 else range(high - 1, low - 1, -1)
            entrances.append(aisle[0])
            pace = 6800 + pick(3801)
            for x in aisle:
                route.append(x)
                duration[x] = pace + pick(1201)
            duration[aisle[-1]] += 2200 + pick(3001)
            low = high
        for i in range(1, patrol):
            nxt[route[i - 1]] = route[i]
        nxt[route[-1]] = route[0]
        duration[route[-1]] += 1400 * (lanes - 1)

        # Local spill jobs end at a shared return waypoint. The regular
        # patrol never issues the spill job a second time.
        if side:
            gate = base + patrol
            nxt[gate] = route[0]
            duration[gate] = 3500 + pick(4001)
            start = gate + 1
            while start < base + size:
                spots.append(start)
                stop = min(base + size, start + 2 + pick(9))
                for x in range(start, stop):
                    duration[x] = 12500 + pick(13001)
                    nxt[x] = x + 1
                nxt[stop - 1] = gate
                start = stop
        base += size

    cost = tuple(ms - 10000 for ms in duration)
    queries = []
    minimum = horizon // 2
    for i in range(m):
        choice = pick(10)
        if choice < 5:
            start = pick(n)
        elif choice < 8 or not spots:
            start = entrances[pick(len(entrances))]
        else:
            start = spots[pick(len(spots))]
        steps = horizon if i == 0 else minimum + pick(horizon - minimum + 1)
        queries.append((start, steps))
    return tuple(nxt), cost, tuple(queries)


def direct(nxt, cost, queries):
    """Accumulate signed milliseconds for each completed instruction."""
    answers = []
    for x, steps in queries:
        deviation = 0
        for _ in range(steps):
            deviation += cost[x]
            x = nxt[x]
        answers.append((x, deviation))
    return tuple(answers)

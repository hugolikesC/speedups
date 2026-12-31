"""Parcel locations and signed travel delays along fixed sorting tracks."""


def generate(seed, n, m, horizon):
    """Build independent sorter loops, merging infeed lines and tracking requests."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid tracking job size")

    # Fixed integer draws keep the same routes and query starts at each horizon.
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(width):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * width) >> 64

    nxt = [0] * n
    cost = [0] * n
    entries = []
    base = 0
    while base < n:
        stop = min(n, base + 72 + pick(249))
        if n - stop < 24:
            stop = n
        count = stop - base
        ring = max(1, count * (35 + pick(31)) // 100)
        end = base + ring
        bias = pick(71) - 35

        # Departing a sensor charges the next segment's time minus 500 ms.
        # Each circuit passes one slower identification station.
        for sensor in range(base, end):
            nxt[sensor] = sensor + 1
            cost[sensor] = bias + pick(121) - 60
        nxt[end - 1] = base
        cost[end - 1] += 150

        first = end
        while first < stop:
            entries.append(first)
            last = min(stop, first + 4 + pick(21)) - 1
            if first > end and pick(3) == 0:
                target = end + pick(first - end)
            else:
                target = base + pick(ring)
            for sensor in range(first, last):
                nxt[sensor] = sensor + 1
                cost[sensor] = pick(81) - 95
            # Feeders enter the circuit or a previously installed line.
            nxt[last] = target
            cost[last] = 100 + pick(211)
            first = last + 1
        base = stop

    queries = []
    lower = horizon // 2
    for i in range(m):
        if entries and pick(5) < 3:
            start = entries[pick(len(entries))]
        else:
            start = pick(n)
        steps = horizon if i == 0 else lower + pick(horizon - lower + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Follow each parcel one segment at a time, starting on schedule."""
    answers = []
    for sensor, steps in queries:
        delay = 0
        for _ in range(steps):
            delay += cost[sensor]
            sensor = nxt[sensor]
        answers.append((sensor, delay))
    return tuple(answers)

"""Hands-on labour seconds for servicing venue entrance turnstiles."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid workload dimensions")

    # Fixed 64-bit arithmetic keeps the same draw sequence across platforms.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    nxt = []
    cost = []
    banks = []
    while len(nxt) < n:
        base = len(nxt)
        room = n - base
        lanes = min(room, 2 + draw(7) + draw(8))
        days = min(room // lanes, (7, 7, 7, 14, 14, 28)[draw(6)])
        scheduled = lanes * days
        starts = tuple(base + d + (lanes - 1) * days * (d & 1) for d in range(days))
        rotation = draw(7)

        # Records are filed by machine. Technicians reverse direction each round.
        for lane in range(lanes):
            cleaning = 40 + draw(41)
            brush_day = (lane + rotation) % 7
            for day in range(days):
                other = lane - 1 if day & 1 else lane + 1
                seconds = cleaning + draw(21)
                if day % 7 == brush_day:
                    seconds += 90 + draw(121)
                if 0 <= other < lanes:
                    nxt.append(base + other * days + day)
                else:
                    nxt.append(starts[(day + 1) % days])
                    seconds += 30 + draw(51)  # stow tools and close the round
                cost.append(seconds)

        # A pending work order can interrupt any scheduled ticket. Its remaining
        # stages are inspection, brush replacement and a final test as applicable.
        spare = room - scheduled
        if spare < lanes:
            pending = spare
        elif draw(3):
            pending = draw(lanes + 1)
        else:
            pending = 0
        orders = []
        while pending:
            orders.append(len(nxt))
            resume = base + draw(scheduled)
            stages = min(pending, 1 + draw(3))
            pending -= stages
            if stages == 3:
                nxt.append(len(nxt) + 1)
                cost.append(75 + draw(91))
            if stages >= 2:
                nxt.append(len(nxt) + 1)
                cost.append(180 + draw(301))
            nxt.append(resume)
            cost.append(45 + draw(76))
        banks.append((base, scheduled, starts, orders))

    # Dispatchers often check several positions in one bank before switching.
    queries = []
    low = horizon // 2
    width = horizon - low + 1
    for i in range(m):
        if i == 0 or draw(4) == 0:
            base, scheduled, starts, orders = banks[draw(len(banks))]
        mode = draw(10)
        if mode < 4:
            start = starts[draw(len(starts))]
        elif mode < 6 and orders:
            start = orders[draw(len(orders))]
        else:
            start = base + draw(scheduled)
        steps = horizon if i == 0 else low + draw(width)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    results = []
    append = results.append
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        append((state, total))
    return tuple(results)

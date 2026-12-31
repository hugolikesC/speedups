"""Estimate net operating cost over fixed courier shuttle routes."""


def generate(seed, n, m, horizon):
    """Build service circuits, their depot connections and dispatch forecasts."""
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(bound):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * bound) >> 64

    nxt, cost = [], []
    origins, service = [], []

    def record(destination, blocks, drops):
        # One block is 100 metres. Include staging, driving and unloading.
        minutes = 1 + (blocks + 5) // 6 + (drops + 3) // 4
        cost.append(minutes * labor + blocks * mileage - drops * fee)
        nxt.append(destination)

    def feeder(destination, count):
        # Number approach legs from the junction back toward the depot.
        for _ in range(min(count, n - len(nxt))):
            record(destination, 24 + draw(156), 0)
            destination = len(nxt) - 1
        return destination

    while len(nxt) < n:
        base = len(nxt)
        origins.append(base)
        labor = 480 + draw(241)
        mileage = 38 + draw(26)
        fee = 900 + draw(1301)
        urban = draw(4) != 0
        radius, capacity = (30, 20) if urban else (78, 8)
        length = min(n - base, 6 + draw(13) + draw(20))
        for i in range(length):
            service.append(base + i)
            if i + 1 == length:
                record(base, 12 + draw(100), 0)
            else:
                record(base + i + 1, 3 + draw(radius), 1 + draw(capacity))

        # Local depots share the final approach to a service circuit.
        for gate in range(1 + draw(4)):
            if len(nxt) == n:
                break
            entry = base if gate == 0 else base + draw(length)
            first = len(nxt)
            junction = feeder(entry, 1 + draw(6))
            for branch in range(2 + draw(4)):
                if len(nxt) == n:
                    break
                join = junction if branch < 2 else first + draw(junction - first + 1)
                count = 2 + draw(8)
                if draw(6) == 0:
                    count += 8 + draw(12)
                origins.append(feeder(join, count))

    lower = horizon // 2
    queries = []
    for i in range(m):
        # Dispatchers sometimes compare another duration from the same stop.
        if not i or draw(4):
            kind = draw(10)
            if kind < 5:
                start = origins[draw(len(origins))]
            elif kind < 8:
                start = service[draw(len(service))]
            else:
                start = draw(n)
        ticks = horizon if not i else lower + draw(horizon - lower + 1)
        queries.append((start, ticks))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for state, ticks in queries:
        total = 0
        for _ in range(ticks):
            total += cost[state]
            state = nxt[state]
        answers.append((state, total))
    return tuple(answers)

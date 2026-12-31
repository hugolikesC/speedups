"""Empty truck repositioning costs relative to a fixed per-load allowance."""


def generate(seed, n, m, horizon):
    # A fixed integer sequence makes the board independent of Python's RNG.
    state = 1 + seed % 2147483646

    def draw(count):
        nonlocal state
        state = (48271 * state) % 2147483647
        return state * count // 2147483647

    nxt = []
    cost = []
    hub_returns = []
    while len(nxt) < n:
        base = len(nxt)
        size = min(n - base, 32 + draw(80) + draw(96))
        towns = min(size, 3 + draw(6))
        spacing = 45 + draw(51)
        hub = towns // 2
        by_town = [[] for _ in range(towns)]
        docks = []
        drops = []

        # One region has several towns along a freight corridor. Every
        # town offers pickups. The central depot handles extra shuttle runs.
        for lane in range(size):
            if lane < towns:
                origin = lane
            else:
                origin = hub if draw(4) == 0 else draw(towns)
            if towns == 1:
                destination = origin
            elif origin != hub and draw(3) == 0:
                destination = hub
            else:
                destination = (origin + 1 + draw(towns - 1)) % towns

            by_town[origin].append(lane)
            gate = 450 + draw(1401) if draw(5) == 0 else 0
            staging = 60 * (5 + draw(31))
            docks.append((origin * spacing + draw(31), draw(31), gate + staging))
            drops.append((destination, destination * spacing + draw(31), draw(31)))
            if destination == hub:
                hub_returns.append(base + lane)

        # A regional standby load is always available. Most dispatch
        # windows also have up to two compatible local appointments.
        for town, x, y in drops:
            options = [draw(size)]
            if draw(5):
                pool = by_town[town]
                options.append(pool[draw(len(pool))])
                if len(pool) > 1:
                    options.append(pool[draw(len(pool))])

            best = None
            for lane in options:
                px, py, fees = docks[lane]
                km = abs(px - x) + abs(py - y)
                cents = 145 * km + fees
                if best is None or cents < best:
                    selected = lane
                    best = cents
            nxt.append(base + selected)
            cost.append(best - 5000)

    # Sample completed contracts first, so the projection length never
    # influences the initial distribution of trucks.
    starts = []
    for _ in range(m):
        if hub_returns and draw(5) < 2:
            starts.append(hub_returns[draw(len(hub_returns))])
        else:
            starts.append(draw(n))

    low = horizon // 2
    queries = []
    for i, start in enumerate(starts):
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for lane, steps in queries:
        balance = 0
        for _ in range(steps):
            balance += cost[lane]
            lane = nxt[lane]
        answers.append((lane, balance))
    return tuple(answers)

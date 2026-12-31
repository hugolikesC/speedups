"""Scheduled freight car movements and cumulative contribution in cents."""


def generate(seed, n, m, horizon):
    """Return the next dispatch, signed margin per departure and car requests."""
    state = seed

    def draw(limit):
        # Fixed integer recurrence. Even a one-way choice takes one draw.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & ((1 << 64) - 1)
        return (state * limit) >> 64

    nxt, cost, loaders = [], [], []
    if n == 1:
        # The only assignment is a recurring yard shunt.
        loaders.append(0)
        nxt.append(0)
        cost.append(-200 - draw(601))

    while len(nxt) < n:
        base = len(nxt)
        loaders.append(base)
        remaining = n - base
        legs = min(2 + draw(11), remaining // 2)
        distances = [30 + draw(151) for _ in range(legs)]
        haul = 45 + draw(61)       # cents per car-km, loaded or empty
        freight = 135 + draw(111)  # cents earned per loaded car-km
        dispatch = 200 + draw(601)

        # The return follows the outbound corridor in reverse.
        for km in distances:
            nxt.append(len(nxt) + 1)
            cost.append((freight - haul) * km - dispatch)
        for km in reversed(distances):
            nxt.append(len(nxt) + 1)
            cost.append(-haul * km - dispatch)
        nxt[-1] = base

        # An empty car leaving a shop joins a return leg, the loading yard
        # or an earlier feeder. Leave enough room for a final round trip.
        available = remaining - 2 * legs
        feeders = min(available, draw(legs + 2))
        if available - feeders == 1:
            feeders += 1
        for i in range(feeders):
            join = draw(legs + i + 1)
            nxt.append(base if not join else base + legs + join - 1)
            cost.append(-haul * (5 + draw(76)) - dispatch)

    queries = []
    low = horizon // 2
    for i in range(m):
        # Cars released together can start on the same assignment.
        if i == 0 or draw(4):
            start = loaders[draw(len(loaders))] if draw(3) == 0 else draw(n)
        steps = horizon if i == 0 else low + draw(horizon - low + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    append = answers.append
    for car, steps in queries:
        margin = 0
        for _ in range(steps):
            margin += cost[car]
            car = nxt[car]
        append((car, margin))
    return tuple(answers)

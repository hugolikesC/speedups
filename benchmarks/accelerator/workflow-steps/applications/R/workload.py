"""Forecast a book trolley's next stop and elapsed service time."""


def generate(seed, n, m, horizon):
    """Build shelving rounds, intake paths and independent dispatch queries."""
    # Fixed integer recurrence. The bound affects only the returned value.
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(bound):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * bound) >> 64

    nxt = [0] * n
    cost = [0] * n
    desks = []
    intakes = []
    desk = 0
    while desk < n:
        # Fit a local round to the remaining stops, folding a short last
        # aisle into the current section rather than opening a new desk.
        bays = 5 + pick(12)
        aisles = 2 + pick(11)
        feeders = 1 + pick(8)
        end = min(n, desk + 1 + aisles * bays + feeders)
        if n - end < 12:
            end = n
        feeders = min(feeders, (end - desk) // 4)
        shelf_end = end - feeders

        desks.append(desk)
        nxt[desk] = desk + 1 if desk + 1 < shelf_end else desk
        cost[desk] = 30 + pick(61)
        for stop in range(desk + 1, shelf_end):
            # Each stop includes shelving plus the roll to its successor.
            books = 1 + pick(6)
            seconds = books * (4 + pick(5)) + 2 + pick(5)
            if stop + 1 == shelf_end:
                nxt[stop] = desk
                seconds += 12 + pick(24)
            else:
                nxt[stop] = stop + 1
                if (stop - desk) % bays == 0:
                    seconds += 6 + pick(10)
            cost[stop] = seconds

        if feeders:
            # Short routes from separate return points share a service lift.
            lift = shelf_end
            nxt[lift] = desk
            cost[lift] = 20 + pick(51)
            branch = lift + 1
            if branch == end:
                intakes.append(lift)
            while branch < end:
                intakes.append(branch)
                limit = min(end, branch + 1 + pick(3))
                for stop in range(branch, limit):
                    nxt[stop] = stop + 1 if stop + 1 < limit else lift
                    cost[stop] = 5 + pick(16)
                branch = limit
        desk = end

    queries = []
    lower = horizon // 2
    for i in range(m):
        kind = pick(5)
        if kind < 2 and intakes:
            start = intakes[pick(len(intakes))]
        elif kind < 3:
            start = desks[pick(len(desks))]
        else:
            start = pick(n)
        # Each later request consumes one draw even at a zero horizon.
        steps = horizon if i == 0 else lower + pick(horizon - lower + 1)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for stop, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[stop]
            stop = nxt[stop]
        answers.append((stop, seconds))
    return tuple(answers)

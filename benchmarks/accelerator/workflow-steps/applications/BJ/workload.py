"""Follow reusable library totes from collection runs onto branch shuttles."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid stop count, request count or horizon")

    # Use a fixed integer recurrence so the same seed gives the same manifest.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    # Dispatch identifiers are independent of the order of stops on a run.
    slots = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        slots[i], slots[j] = slots[j], slots[i]

    nxt = [0] * n
    cost = [0] * n
    docks = []
    pickups = []
    start = 0
    while start < n:
        # Absorb a small remainder into the final service district.
        end = min(n, start + 20 + draw(61))
        if n - end < 8:
            end = n
        size = end - start
        stops = min(size, max(2, size * (50 + draw(26)) // 100))
        limit = start + stops
        transfer = (slots[start],)
        if stops >= 12:
            transfer += (slots[start + stops // 2],)
        docks.extend(transfer)
        handling = 18 + draw(8)

        # A shuttle circulates through the district, including its sorting docks.
        for i in range(start, limit):
            origin = slots[i]
            target = slots[i + 1] if i + 1 < limit else slots[start]
            km = 1 + draw(18) if stops > 1 else 0
            nxt[origin] = target
            cost[origin] = handling + 3 * km + (12 if target in transfer else 0) - 60

        # Each local collection van finishes at a shuttle dock.
        first = limit
        while first < end:
            last = min(end, first + 1 + draw(7))
            dock = transfer[draw(len(transfer))]
            pickups.append(slots[first])
            for i in range(first, last):
                origin = slots[i]
                km = 3 + draw(30)
                nxt[origin] = slots[i + 1] if i + 1 < last else dock
                cost[origin] = handling + 3 * km + (12 if i + 1 == last else 0) - 60
            first = last
        start = end

    # Several totes can leave together. The rest start at busy docks, the
    # beginning of a pickup run, or an arbitrary dispatch stop.
    starts = []
    for _ in range(m):
        source = draw(10)
        if source == 0 and starts:
            origin = starts[-1]
        elif source < 3:
            origin = docks[draw(len(docks))]
        elif source < 6 and pickups:
            origin = pickups[draw(len(pickups))]
        else:
            origin = draw(n)
        starts.append(origin)

    # Vary only observation lengths when changing the reporting horizon.
    lower = horizon // 2
    span = horizon - lower + 1
    queries = tuple(
        (origin, horizon if i == 0 else lower + draw(span))
        for i, origin in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    answers = []
    for stop, legs in queries:
        cents = 0
        for _ in range(legs):
            cents += cost[stop]
            stop = nxt[stop]
        answers.append((stop, cents))
    return tuple(answers)

"""Compare two timetables for a fleet of sightseeing buses."""


def generate(seed, n, m, horizon):
    """Build scheduled movements and dispatch requests using integer draws."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid service dimensions")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    nxt = []
    cost = []
    departures = []
    pickups = []
    while len(nxt) < n:
        hub = len(nxt)
        remaining = n - hub
        sections = min(5 + draw(10), remaining)
        runs = min(1 + draw(5), remaining // sections)
        rotation_end = hub + sections * runs
        end = min(n, rotation_end + 4 + draw(3 * sections))
        if n - end < 5:
            end = n

        # The route repeats with distinct scheduled departures. A street
        # change applies to all departures, plus a correction per run.
        street = [15 * (draw(17) - 8) for _ in range(sections - 1)]
        for block in range(hub, rotation_end):
            leg = (block - hub) % sections
            if leg == 0:
                departures.append(block)
                traffic = 15 * (draw(7) - 2)
            if leg == sections - 1:
                change = 30 * (draw(11) - 5)
            else:
                change = street[leg] + traffic
            cost.append(change)
            nxt.append(block + 1 if block + 1 < rotation_end else hub)

        # Several hotel runs share the approach to the departure hub.
        # These morning pickups are outside the repeating tour rotation.
        if rotation_end < end:
            approach = len(nxt)
            gate = min(end, approach + 1 + draw(3))
            for block in range(approach, gate):
                nxt.append(block + 1 if block + 1 < gate else hub)
                cost.append(15 * (draw(13) - 5))
            if gate == end:
                pickups.append(approach)
            while len(nxt) < end:
                first = len(nxt)
                pickups.append(first)
                last = min(end, first + 1 + draw(6))
                for block in range(first, last):
                    nxt.append(block + 1 if block + 1 < last else approach)
                    cost.append(30 * (draw(9) - 4))

    # Choose all starts before applying a planning horizon. Dispatchers
    # usually ask at a scheduled departure or the first hotel pickup.
    starts = []
    for _ in range(m):
        kind = draw(10)
        if kind < 4:
            starts.append(departures[draw(len(departures))])
        elif kind < 8 and pickups:
            starts.append(pickups[draw(len(pickups))])
        else:
            starts.append(draw(n))

    low = horizon // 2
    width = horizon - low + 1
    queries = tuple(
        (start, horizon if i == 0 else low + draw(width))
        for i, start in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Return the next block and change in scheduled seconds per request."""
    answers = []
    for block, steps in queries:
        seconds = 0
        for _ in range(steps):
            seconds += cost[block]
            block = nxt[block]
        answers.append((block, seconds))
    return tuple(answers)

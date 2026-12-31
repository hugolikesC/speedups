"""Plan hands-on time for cleaning rounds in community centre rooms."""


def generate(seed, n, m, horizon):
    """Number cards by room, then connect them in the order crews work."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid checklist dimensions")

    # Fixed integer recurrence and scaling keep the draws reproducible.
    mask = (1 << 64) - 1
    state = (seed + 761891) & mask

    def draw(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    nxt = list(range(1, n + 1))
    cost = []
    rounds = []
    resets = []
    while len(cost) < n:
        remaining = n - len(cost)
        tasks = min(3, remaining)
        visits = min(2 + draw(4), remaining // tasks)
        rooms = min(4 + draw(17), max(1, remaining // (tasks * visits + 5)))
        spare = remaining - rooms * tasks * visits
        schedule = [[] for _ in range(visits)]

        for _ in range(rooms):
            area = 20 + draw(91)
            tables = 1 + draw(area // 6)
            seats = tables * (2 + draw(4))
            bins = 1 + area // 40

            # Each visit empties bins, wipes tables and vacuums. Some
            # rooms also get their skirting boards dusted once a week.
            for visit in range(visits):
                entry = len(cost)
                busy = draw(3)
                times = (bins * (20 + 5 * busy), tables * (15 + 5 * busy), area * (3 + busy))
                cost.extend(times[:tasks])
                if visit == visits - 1 and spare and draw(4):
                    cost.append(45 + area)
                    spare -= 1
                schedule[visit].append((entry, len(cost) - 1))

            # After a booking, a one-off checklist puts the room back in
            # order, then joins the scheduled visit for that same room.
            if spare and draw(5) < 2:
                resets.append(len(cost))
                restore = (15 * tables, 6 * seats, 30 + 5 * tables, 45, 60)
                length = min(spare, 2 + draw(4))
                cost.extend(restore[:length])
                spare -= length
                nxt[len(cost) - 1] = schedule[draw(visits)][-1][0]

        # Consecutive rounds start at alternating ends of the corridor.
        first = schedule[0][0][0]
        previous = None
        for day, blocks in enumerate(schedule):
            if day & 1:
                blocks.reverse()
            rounds.append(blocks[0][0])
            for entry, last in blocks:
                if previous is not None:
                    nxt[previous] = entry
                previous = last
        # A final one or two cards cover cart return and a supply count.
        leftover = n - len(cost)
        if 0 < leftover < 3:
            nxt[previous] = len(cost)
            cost.extend((60, 90)[:leftover])
            previous = len(cost) - 1
        nxt[previous] = first

    # Queries come from scheduled starts, room resets and paused work.
    starts = []
    for _ in range(m):
        kind = draw(10)
        if kind < 5:
            starts.append(rounds[draw(len(rounds))])
        elif kind < 7 and resets:
            starts.append(resets[draw(len(resets))])
        else:
            starts.append(draw(n))

    minimum = horizon // 2
    count = horizon - minimum + 1
    queries = tuple(
        (start, horizon if i == 0 else minimum + draw(count))
        for i, start in enumerate(starts)
    )
    return tuple(nxt), tuple(cost), queries


def direct(nxt, cost, queries):
    """Return the next card and elapsed work in seconds for each request."""
    results = []
    for card, steps in queries:
        elapsed = 0
        for _ in range(steps):
            elapsed += cost[card]
            card = nxt[card]
        results.append((card, elapsed))
    return tuple(results)

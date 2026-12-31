"""Audio tour timing differences on waymarked walking circuits."""


def generate(seed, n, m, horizon):
    # Multiplication and high-bit scaling keep the number of draws fixed
    # even when a requested duration range contains just one value.
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(count):
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * count) >> 64

    nxt = [0] * n
    cost = [0] * n
    visits = []
    first = 0
    while first < n:
        size = 16 + draw(32) + draw(36)
        if draw(8) == 0:
            size += 45 + draw(90)
        size = min(size, n - first)
        end = first + size
        loop = min(size, max(2, size * (54 + draw(28)) // 100))

        # Survey numbers within a district need not follow the tour.
        ids = list(range(first, end))
        for i in range(size-1, 0, -1):
            j = draw(i+1)
            ids[i], ids[j] = ids[j], ids[i]
        for i in range(loop):
            nxt[ids[i]] = ids[(i+1) % loop]

        # Gate trails can meet on the way to a popular landmark.
        landmark = ids[draw(loop)]
        gates = [landmark]
        cursor = loop
        while cursor < size:
            length = min(size-cursor, 1 + draw(4) + draw(5))
            gates.append(ids[cursor])
            join = landmark if draw(3) == 0 else ids[draw(cursor)]
            stop = cursor + length
            for k in range(cursor, stop-1):
                nxt[ids[k]] = ids[k+1]
            nxt[ids[stop-1]] = join
            cursor = stop

        # Differences are in seconds. Narration assumes 80 s per 100 m,
        # rounded to the nearest 15 s. Uphill and crossing delays are fixed.
        pace = 67 + draw(21)
        relief = 2 + draw(9)
        elevation = [draw(relief) for _ in range(size)]
        for x in range(first, end):
            metres = 60 + 5 * draw(31)
            rise = elevation[nxt[x]-first] - elevation[x-first]
            crossing = 10 + draw(26) if draw(10) == 0 else 0
            walk = (pace * metres + 50) // 100 + 5 * max(0, rise) + crossing
            narration = 15 * ((4 * metres // 5 + 7) // 15)
            cost[x] = walk - narration

        # Weight destinations by typical attendance. One group may start
        # together, use another gate or resume the tour partway through.
        district = (first, size, gates)
        visits.extend([district] * (1 + draw(4) * draw(5)))
        first = end

    queries = []
    remaining = 0
    low = horizon // 2
    for i in range(m):
        if remaining == 0:
            first, size, gates = visits[draw(len(visits))]
            meeting = gates[draw(len(gates))]
            remaining = 1 + draw(7)
            start = meeting
        else:
            mode = draw(10)
            if mode < 5:
                start = meeting
            elif mode < 8:
                start = gates[draw(len(gates))]
            else:
                start = first + draw(size)
        remaining -= 1
        steps = low + draw(horizon - low + 1)
        queries.append((start, steps if i else horizon))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Follow the signs and charge the outgoing leg at every waypoint."""
    answers = []
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        answers.append((x, total))
    return tuple(answers)

"""Forecast warehouse cart positions and schedule drift in seconds."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("route dimensions outside the supported range")
    mask = (1 << 64) - 1
    state = seed & mask

    def draw(limit):
        # Fixed integer generator. One state change for any limit.
        nonlocal state
        state = (6364136223846793005 * state + 1442695040888963407) & mask
        return (state * limit) >> 64

    # Scanner IDs do not follow the physical order of the lanes.
    scanners = list(range(n))
    for i in range(n - 1, 0, -1):
        j = draw(i + 1)
        scanners[i], scanners[j] = scanners[j], scanners[i]

    nxt = [0] * n
    cost = [0] * n
    docks = []
    launches = []
    first = 0
    while first < n:
        end = min(n, first + 48 + draw(96))
        if n - end < 16:
            end = n
        size = end - first
        ring = min(size, max(3, size * (35 + draw(26)) // 100))
        docks.append(scanners[first])
        for pos in range(first, first + ring):
            point = scanners[pos]
            nxt[point] = scanners[pos + 1 if pos + 1 < first + ring else first]
            service = 38 + draw(18) if pos == first else 6 + draw(11)
            cost[point] = service + 5 + draw(10) - 20

        # Build each feeder from the circuit outward. The cart travels
        # the other way, from its launch spur through a common aisle.
        cursor = first + ring
        while cursor < end:
            gate = scanners[first + draw(ring)]
            aisle = cursor
            aisle_end = min(end, aisle + 2 + draw(7))
            for pos in range(aisle, aisle_end):
                point = scanners[pos]
                nxt[point] = gate if pos == aisle else scanners[pos - 1]
                cost[point] = 3 + draw(8) + 5 + draw(10) - 20
            cursor = aisle_end
            if cursor == end:
                launches.append(scanners[cursor - 1])
                break
            for _ in range(2 + draw(3)):
                merge = scanners[aisle + draw(aisle_end - aisle)]
                stop = min(end, cursor + 2 + draw(6))
                for pos in range(cursor, stop):
                    point = scanners[pos]
                    nxt[point] = merge if pos == cursor else scanners[pos - 1]
                    service = 24 + draw(12) if pos == stop - 1 else draw(4)
                    cost[point] = service + 5 + draw(10) - 20
                launches.append(scanners[stop - 1])
                cursor = stop
                if cursor == end:
                    break
        first = end

    # Most requests forecast departures. The rest start at a dock or
    # use a scanner observation from anywhere on the route.
    launches = launches or scanners
    minimum = horizon // 2
    queries = []
    for i in range(m):
        kind = draw(4)
        starts = launches if kind < 2 else docks if kind == 2 else scanners
        origin = starts[draw(len(starts))]
        steps = horizon if i == 0 else minimum + draw(horizon - minimum + 1)
        queries.append((origin, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    answers = []
    for point, steps in queries:
        drift = 0
        for _ in range(steps):
            drift += cost[point]
            point = nxt[point]
        answers.append((point, drift))
    return tuple(answers)

"""Preview destinations and distances in a synthetic trail map catalogue."""


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid catalogue size or itinerary length")
    mask = (1 << 64) - 1
    state = seed & mask

    def pick(limit):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return state * limit >> 64

    successor = [0] * n
    metres = [0] * n
    trailheads = []
    base = 0
    while base < n:
        stop = min(n, base + 8 + pick(25) + pick(32))
        if n - stop < 5:
            stop = n
        size = stop - base
        core = size - pick(1 + size // 2) if size >= 5 else size
        trailheads.append(base)
        if core >= 4 and pick(3):
            # Outbound and return pages are adjacent in the catalogue.
            # They describe the same physical leg in opposite directions.
            core -= core & 1
            turnaround = base + core - 1
            for outward in range(base, base + core, 2):
                homeward = outward + 1
                successor[outward] = homeward if homeward == turnaround else outward + 2
                successor[homeward] = homeward - 2 if outward > base else base
                metres[outward] = metres[homeward] = 60 + 5 * pick(89)
        else:
            # A circuit passes each waypoint in one direction.
            turnaround = base + pick(core)
            for point in range(base, base + core):
                successor[point] = point + 1 if point + 1 < base + core else base
                metres[point] = 45 + 5 * pick(72)

        # Alternate approaches reach a common viewpoint. Some start
        # farther along a side trail and share a previous approach.
        first = base + core
        cursor = first
        while cursor < stop:
            trailheads.append(cursor)
            join = turnaround
            if cursor > first and pick(3) == 0:
                join = first + pick(cursor - first)
            end = min(stop, cursor + 2 + pick(8))
            for point in range(cursor, end):
                successor[point] = point + 1 if point + 1 < end else join
                metres[point] = 75 + 5 * pick(106)
            cursor = end
        base = stop

    # A fresh itinerary typically starts at a trailhead. A visitor can
    # also resume at any marked page or adjust a previous preview.
    starts = []
    for i in range(m):
        choice = pick(5)
        if i and choice == 0:
            starts.append(starts[-1])
        elif choice < 3:
            starts.append(trailheads[pick(len(trailheads))])
        else:
            starts.append(pick(n))

    lower = horizon // 2
    width = horizon - lower + 1
    queries = tuple((start, horizon if i == 0 else lower + pick(width))
                    for i, start in enumerate(starts))
    return tuple(successor), tuple(metres), queries


def direct(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        page = start
        distance = 0
        for _ in range(steps):
            distance += cost[page]
            page = nxt[page]
        answers.append((page, distance))
    return tuple(answers)

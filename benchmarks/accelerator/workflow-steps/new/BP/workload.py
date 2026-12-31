"""Label scans required by warehouse bin inspections."""


def generate(seed, n, m, horizon):
    """Build storage zones, a scan count per bin and ordered audit requests."""
    state = 0 if seed is None else seed
    mask = (1 << 64) - 1

    def pick(limit):
        # A fixed integer sequence makes the layout reproducible. The
        # requested limit affects only the returned value, never the state.
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & mask
        return (state * limit) >> 64

    nxt = []
    cost = []
    entrances = []
    while len(nxt) < n:
        bays = 8 + pick(25)
        aisles = 2 + 2 * pick(4)
        circuit = []
        for aisle in range(aisles):
            if len(nxt) == n:
                break
            faces = []
            height = 1 + pick(4)
            capacity = 4 * (1 + pick(3))
            for _ in range(bays):
                if len(nxt) == n:
                    break
                # Floor bin followed by its reserve stacks in location order.
                face = len(nxt)
                faces.append(face)
                nxt.append(face)
                cost.append(1 + pick(capacity + 1))
                stacks = 2 if pick(5) == 0 else 1
                for _ in range(stacks):
                    below = face
                    levels = min(pick(height + 1), n - len(nxt))
                    for _ in range(levels):
                        nxt.append(below)
                        below = len(nxt) - 1
                        cost.append(1 + pick(3))

            if aisle & 1:
                faces.reverse()
            entrances.append(faces[0])
            circuit.extend(faces)

        # Snake through floor bins and return to the first aisle.
        previous = circuit[-1]
        for face in circuit:
            nxt[previous] = face
            previous = face

    queries = []
    low = horizon // 2
    width = horizon - low + 1
    for index in range(m):
        if pick(4) == 0:
            start = entrances[pick(len(entrances))]
        else:
            start = pick(n)
        steps = horizon if index == 0 else low + pick(width)
        queries.append((start, steps))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    results = []
    for location, steps in queries:
        scans = 0
        for _ in range(steps):
            scans += cost[location]
            location = nxt[location]
        results.append((location, scans))
    return tuple(results)

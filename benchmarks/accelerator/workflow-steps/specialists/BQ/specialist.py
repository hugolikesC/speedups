"""Forecast cart arrivals for the bounded warehouse feeder layout."""


def _index(origin, nxt, cost, records, sparse):
    # Integer marks exist only during this discovery. A finished
    # record is a tuple, including on previously indexed feeder lanes.
    point = origin
    path = []
    while True:
        records[point] = len(path)
        path.append(point)
        point = nxt[point]
        found = records.get(point) if sparse else records[point]
        if found is not None:
            break

    if type(found) is int:
        tail = found
        circuit = path[tail:]
        prefix = [0]
        total = 0
        for phase, scanner in enumerate(circuit):
            records[scanner] = (phase, -total, circuit, prefix)
            total += cost[scanner]
            prefix.append(total)
        phase = bias = 0
    else:
        tail = len(path)
        phase, bias, circuit, prefix = found

    # One extra feeder leg postpones entry by one step and charges
    # the drift at its departure scanner.
    for i in range(tail - 1, -1, -1):
        scanner = path[i]
        phase -= 1
        bias += cost[scanner]
        records[scanner] = (phase, bias, circuit, prefix)
    return records[origin]


def solve(nxt, cost, queries):
    if not queries:
        return ()
    # At most 94 circuit scanners and 15 approach scanners per walk.
    sparse = len(nxt) > 109 * len(queries)
    records = None
    results = []
    for point, steps in queries:
        if steps < 15:
            drift = 0
            for _ in range(steps):
                drift += cost[point]
                point = nxt[point]
            results.append((point, drift))
            continue
        if records is None:
            records = {} if sparse else [None] * len(nxt)
        entry = records.get(point) if sparse else records[point]
        if entry is None:
            entry = _index(point, nxt, cost, records, sparse)
        phase, bias, circuit, prefix = entry
        turns, end = divmod(steps + phase, len(circuit))
        results.append((circuit[end], bias + turns * prefix[-1] + prefix[end]))
    return tuple(results)

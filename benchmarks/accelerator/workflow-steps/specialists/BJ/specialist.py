"""Single-call specialist for the library collection runs and shuttles."""


def _bind(start, nxt, cost, index, sparse):
    # Every collection run has at most seven stops before a shuttle dock.
    anchor = start
    lead = 0
    for _ in range(7):
        lead += cost[anchor]
        anchor = nxt[anchor]

    entry = index.get(anchor) if sparse else index[anchor]
    if entry is None:
        # The anchor is on a shuttle. Index one complete lap in travel order.
        stops = []
        prefix = []
        fare = 0
        node = anchor
        while True:
            stops.append(node)
            prefix.append(fare)
            fare += cost[node]
            node = nxt[node]
            if node == anchor:
                break
        for i, node in enumerate(stops):
            index[node] = (stops, prefix, fare, i, prefix[i])

        # The original start may itself be a shuttle stop.
        known = index.get(start) if sparse else index[start]
        if known is not None:
            return known
        entry = index[anchor]

    # Fold the entire seven-leg approach into two offsets. This remains
    # exact even if some of those legs already went around the shuttle.
    stops, prefix, fare, phase, prior = entry
    record = (stops, prefix, fare, phase - 7, prior - lead)
    index[start] = record
    return record


def solve(nxt, cost, queries):
    """Return each destination and cumulative difference from the allowance."""
    if not queries:
        return ()
    if queries[0][1] == 0 and all(legs == 0 for _, legs in queries):
        return queries
    if len(nxt) == 1:
        charge = cost[0]
        return tuple((0, legs * charge) for _, legs in queries)

    # A fresh start can touch at most seven pickup and 65 shuttle stops.
    # Avoid a district-wide allocation for a handful of independent journeys.
    sparse = 128 * len(queries) < len(nxt)
    direct_limit = 72 if sparse else 7
    index = None
    answers = []
    for start, legs in queries:
        if legs <= direct_limit:
            node = start
            total = 0
            for _ in range(legs):
                total += cost[node]
                node = nxt[node]
            answers.append((node, total))
            continue

        if index is None:
            index = {} if sparse else [None] * len(nxt)
        record = index.get(start) if sparse else index[start]
        if record is None:
            record = _bind(start, nxt, cost, index, sparse)
        stops, prefix, fare, phase, prior = record
        laps, end = divmod(phase + legs, len(stops))
        answers.append((stops[end], laps * fare + prefix[end] - prior))
    return tuple(answers)

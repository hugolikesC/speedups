"""One-call irrigation forecasts using shared tails and cycle totals."""


def _trace(start, nxt, cost, memo, find):
    path = []
    state = start
    record = None
    while record is None:
        # Integers are temporary positions on this single unfinished walk.
        memo[state] = len(path)
        path.append(state)
        state = nxt[state]
        record = find(state)

    if type(record) is int:
        cycle = path[record:]
        del path[record:]
        prefix = [0]
        volume = 0
        for position, node in enumerate(cycle):
            memo[node] = (0, position, -volume, cycle, prefix, None)
            volume += cost[node]
            prefix.append(volume)
        depth = phase = credit = 0
    else:
        depth, phase, credit, cycle, prefix, _ = record

    if path:
        # Reuse one indexable segment for all its starting points.
        segment = (depth + len(path), path, state)
        for node in reversed(path):
            depth += 1
            phase -= 1
            credit += cost[node]
            memo[node] = (depth, phase, credit, cycle, prefix, segment)
    return memo[start]


def solve(nxt, cost, queries):
    """Return the final state and litres delivered for every request."""
    if not queries:
        return ()
    # A few gauges may touch only a small fraction of the stations.
    if 32 * len(queries) < len(nxt) or queries[0][1] <= 8:
        memo = {}
        find = memo.get
    else:
        memo = [None] * len(nxt)
        find = memo.__getitem__

    out = []
    append = out.append
    for state, steps in queries:
        if steps <= 8:
            volume = 0
            for _ in range(steps):
                volume += cost[state]
                state = nxt[state]
            append((state, volume))
            continue

        record = find(state)
        if record is None:
            record = _trace(state, nxt, cost, memo, find)
        depth, phase, credit, cycle, prefix, segment = record

        if steps >= depth:
            turns, index = divmod(steps + phase, len(cycle))
            append((cycle[index], credit + turns * prefix[-1] + prefix[index]))
        else:
            # Both endpoints have the same eventual cycle entry. Subtract
            # their credits, skipping whole segments at previously seen joins.
            remaining = depth - steps
            top, path, link = segment
            while top - remaining >= len(path):
                top, path, link = memo[link][5]
            target = path[top - remaining]
            append((target, credit - memo[target][2]))
    return tuple(out)

"""Exact weighted walks using forward orbits and flattened reverse trees."""


def _orbit(nxt, cost, start, horizon):
    """Record a prefix, stopping at the first revisit or the requested end."""
    state = start
    index = {}
    path = []
    prefix = [0]
    while len(path) < horizon and state not in index:
        index[state] = len(path)
        path.append(state)
        prefix.append(prefix[-1] + cost[state])
        state = nxt[state]
    # A fresh endpoint gives a zero period. A repeated endpoint locates
    # the cycle even when it occurs exactly at the exploration limit.
    entry = index.get(state, len(path))
    path.append(state)
    return path, prefix, entry


def _one_start(nxt, cost, queries, pending, answers, horizon, limit):
    start = queries[pending[0]][0]
    path, prefix, entry = _orbit(nxt, cost, start, min(horizon, limit))
    length = len(path) - 1
    period = length - entry
    if not period and length < horizon:
        return False
    price = prefix[-1] - prefix[entry]
    for i in pending:
        steps = queries[i][1]
        if steps <= length:
            answers[i] = path[steps], prefix[steps]
        else:
            turns, offset = divmod(steps - entry, period)
            pos = entry + offset
            answers[i] = path[pos], prefix[pos] + turns * price
    return True


def _sparse(nxt, cost, queries, pending, answers, work):
    # Try short orbits before paying for any graph-sized arrays. Even
    # completely overlapping prefixes share a fixed total discovery budget.
    by_start = {}
    for i in pending:
        by_start.setdefault(queries[i][0], []).append(i)
    limit = len(nxt)
    if work > limit:
        limit //= 4 * len(by_start)
    unresolved = []
    for indices in by_start.values():
        horizon = max(queries[i][1] for i in indices)
        if not _one_start(nxt, cost, queries, indices, answers, horizon, limit):
            unresolved.extend(indices)
    return unresolved


def _forest(nxt, cost, queries, pending, answers):
    n = len(nxt)
    mark = [-1] * n
    following = [-1] * n
    head = [-1] * n
    link = [-1] * len(queries)
    cycles = []
    prefix = [0]
    ends = []

    for i in pending:
        start = queries[i][0]
        link[i] = head[start]
        head[start] = i
        if mark[start] != -1:
            continue

        # Thread this new path in reverse, from its last vertex to start.
        x = start
        prev = -1
        while mark[x] == -1:
            mark[x] = start
            following[x] = prev
            prev = x
            x = nxt[x]
        if mark[x] != start:
            # Insert a new first child and its descendants immediately
            # after the join vertex in that tree's depth-first order.
            following[start] = following[x]
            following[x] = prev
            continue

        # x starts a new cycle. Keep the tail attached to x and detach
        # the other cycle edges. Store all cycles in contiguous slices.
        cycles.append(x)
        prefix.append(prefix[-1] + cost[x])
        y = nxt[x]
        while y != x:
            following[y] = -1
            cycles.append(y)
            prefix.append(prefix[-1] + cost[y])
            y = nxt[y]
        ends.append(len(cycles))

    # The discovery tags can now hold depths. Along the active tree path
    # distance[d] charges the first d tail steps, excluding the cycle root.
    depths = mark
    capacity = n - len(cycles) + 1
    path = [0] * capacity
    distance = [0] * capacity
    lo = 0
    for hi in ends:
        period = hi - lo
        price = prefix[hi] - prefix[lo]
        for pos in range(lo, hi):
            x = cycles[pos]
            path[0] = x
            depths[x] = 0
            depth = 0
            total = 0
            while True:
                i = head[x]
                while i != -1:
                    remaining = depth - queries[i][1]
                    if remaining >= 0:
                        answers[i] = path[remaining], total - distance[remaining]
                    else:
                        turns, offset = divmod(pos - lo - remaining, period)
                        target = lo + offset
                        answers[i] = (cycles[target],
                                      total + turns * price + prefix[target] - prefix[pos])
                    i = link[i]
                x = following[x]
                if x == -1:
                    break
                # Preorder guarantees that the parent is still on the
                # current path. One overwrite discards a finished branch.
                parent_depth = depths[nxt[x]]
                depth = parent_depth + 1
                depths[x] = depth
                path[depth] = x
                total = distance[parent_depth] + cost[x]
                distance[depth] = total
        lo = hi


def solve(nxt, cost, queries):
    """Return the final state and total cost for each request in order."""
    if not queries:
        return ()
    answers = [None] * len(queries)
    pending = []
    first = -1
    same = True
    horizon = work = 0
    short = max(4, min(16, len(nxt) // len(queries)))
    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = start, 0
            continue
        other = nxt[start]
        if steps == 1:
            answers[i] = other, cost[start]
        elif other == start:
            answers[i] = start, steps * cost[start]
        elif nxt[other] == start:
            pairs, odd = divmod(steps, 2)
            answers[i] = (other if odd else start,
                          pairs * (cost[start] + cost[other]) + odd * cost[start])
        elif steps <= short:
            x = other
            total = cost[start]
            for _ in range(1, steps):
                total += cost[x]
                x = nxt[x]
            answers[i] = x, total
        else:
            if first == -1:
                first = start
            elif start != first:
                same = False
            pending.append(i)
            work += steps
            if steps > horizon:
                horizon = steps

    if not pending:
        return tuple(answers)
    if same:
        _one_start(nxt, cost, queries, pending, answers, horizon, len(nxt))
        return tuple(answers)
    if work <= len(nxt) or 64 * len(pending) <= len(nxt):
        pending = _sparse(nxt, cost, queries, pending, answers, work)
    if pending:
        _forest(nxt, cost, queries, pending, answers)
    return tuple(answers)

"""Exact weighted walks using a reverse forest over requested orbits."""


def _few(nxt, cost, state, steps):
    """Detect a full lap using a stationary marker in doubling blocks."""
    total = 0
    if steps > 32:
        block = 1
        while steps > block:
            anchor = state
            base = total
            for length in range(1, block + 1):
                total += cost[state]
                state = nxt[state]
                if state == anchor:
                    laps, steps = divmod(steps - length, length)
                    total += laps * (total - base)
                    break
            else:
                steps -= block
                block *= 2
                continue
            break
    for _ in range(steps):
        total += cost[state]
        state = nxt[state]
    return state, total


def _forest(nxt, starts):
    """Link incoming states, cutting the closing edge of each new cycle."""
    n = len(nxt)
    owner = [None] * n
    first = [None] * n
    sibling = None
    entries = []
    for start in starts:
        if owner[start] is not None:
            continue
        previous = None
        state = start
        while owner[state] is None:
            owner[state] = start
            first[state] = previous
            previous = state
            state = nxt[state]
        if owner[state] == start:
            # The final edge goes back to this path. Leave it unlinked.
            entries.append(state)
        else:
            # The new path meets an older path. Prepend its last state.
            if first[state] is not None:
                if sibling is None:
                    sibling = [None] * n
                sibling[previous] = first[state]
            first[state] = previous
    return entries, first, sibling


def _one_start(nxt, cost, queries, out, index, start, limit, request):
    """Build only the requested prefix of one shared trajectory."""
    path = []
    sums = [0]
    state = start
    while len(path) < limit and index[state] is None:
        index[state] = len(path)
        path.append(state)
        sums.append(sums[-1] + cost[state])
        state = nxt[state]
    end = len(path)
    entry = index[state]
    if entry is not None:
        period = end - entry
        lap = sums[end] - sums[entry]
    path.append(state)
    while request is not None:
        following = out[request]
        steps = queries[request][1]
        if steps <= end:
            out[request] = path[steps], sums[steps]
        else:
            # This branch is reachable only when a repeated state
            # ended discovery before the largest requested step.
            laps, offset = divmod(steps - entry, period)
            j = entry + offset
            out[request] = path[j], sums[j] + laps * lap
        request = following
    return path


def _history(nxt, cost, node, depth, charge):
    """Recover one active branch only if a request ends before the ring."""
    path = [None] * depth
    sums = [None] * depth
    for i in range(depth - 1, -1, -1):
        path[i] = node
        sums[i] = charge
        charge -= cost[node]
        node = nxt[node]
    return path, sums


def _indexed(nxt, cost, queries, out, head, starts):
    entries, first, sibling = _forest(nxt, starts)
    for entry in entries:
        ring = []
        prefix = [0]
        state = entry
        while True:
            ring.append(state)
            prefix.append(prefix[-1] + cost[state])
            state = nxt[state]
            if state == entry:
                break
        period = len(ring)
        lap = prefix[-1]

        # The original cycle predecessor is the last incoming link except
        # at the cut. All links before it lead to disjoint incoming trees.
        predecessor = None
        for phase, root in enumerate(ring):
            request = head[root]
            while request is not None:
                following = out[request]
                laps, j = divmod(phase + queries[request][1], period)
                out[request] = ring[j], laps * lap + prefix[j] - prefix[phase]
                request = following

            node = first[root]
            if node is not None and node != predecessor:
                # Until a request ends inside a tail, only a scalar depth
                # and charge are needed between successive forks.
                path = sums = None
                depth = charge = 0
                forks = []
                while True:
                    peer = sibling[node] if sibling is not None else None
                    if peer is not None and peer != predecessor:
                        forks.append((depth, charge, peer))
                    depth += 1
                    charge += cost[node]
                    if path is not None:
                        path.append(node)
                        sums.append(charge)
                    request = head[node]
                    while request is not None:
                        following = out[request]
                        remaining = queries[request][1] - depth
                        if remaining < 0:
                            if path is None:
                                path, sums = _history(nxt, cost, node, depth, charge)
                            # Slot zero is the first state outside the ring.
                            target = -remaining - 1
                            out[request] = path[target], charge - sums[target]
                        else:
                            laps, j = divmod(phase + remaining, period)
                            out[request] = ring[j], charge + laps * lap + prefix[j] - prefix[phase]
                        request = following
                    node = first[node]
                    if node is None:
                        if not forks:
                            break
                        depth, charge, node = forks.pop()
                        if path is not None:
                            del path[depth:]
                            del sums[depth:]
            predecessor = root


def solve(nxt, cost, queries):
    """Return each endpoint and signed cost in the original request order."""
    m = len(queries)
    if not m:
        return ()
    n = len(nxt)
    # A few walks or a small total step budget need no state-sized arrays.
    if m <= 3 or (16 * m <= n and sum(t for _, t in queries) <= n):
        return tuple(_few(nxt, cost, x, t) for x, t in queries)

    out = [None] * m
    starts = []
    head = None
    longest = 0
    for i, (state, steps) in enumerate(queries):
        if steps == 0:
            out[i] = state, 0
        elif steps == 1:
            out[i] = nxt[state], cost[state]
        elif nxt[state] == state:
            out[i] = state, steps * cost[state]
        elif steps <= 8:
            total = 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            out[i] = state, total
        elif nxt[nxt[state]] == state:
            other = nxt[state]
            pairs, extra = divmod(steps, 2)
            total = pairs * (cost[state] + cost[other])
            out[i] = (other, total + cost[state]) if extra else (state, total)
        else:
            if head is None:
                head = [None] * n
            if head[state] is None:
                starts.append(state)
            # The answer slot is the link to the preceding request at
            # this state until its actual answer becomes available.
            out[i] = head[state]
            head[state] = i
            if steps > longest:
                longest = steps
    groups = len(starts)
    if groups == 1:
        start = starts[0]
        request, head[start] = head[start], None
        _one_start(nxt, cost, queries, out, head, start, longest, request)
    elif groups and groups * longest <= n:
        # Even if every route is disjoint, their prefixes fit in the
        # state budget. Recycle the request-head array as a position map.
        requests = [head[start] for start in starts]
        for start in starts:
            head[start] = None
        for start, request in zip(starts, requests):
            path = _one_start(nxt, cost, queries, out, head, start, longest, request)
            for state in path:
                head[state] = None
    elif groups:
        _indexed(nxt, cost, queries, out, head, starts)
    return tuple(out)

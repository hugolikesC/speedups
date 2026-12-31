"""Exact batched walks through a functional graph."""


def _probe(nxt, cost, state, steps, limit):
    """Try a single orbit with constant space and doubling checkpoints."""
    done = total = 0
    width = 1
    while done < limit:
        anchor = state
        base = total
        count = min(width, limit - done)
        for length in range(1, count + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                # The block so far is one exact lap starting at anchor.
                laps, rest = divmod(steps - done - length, length)
                total += laps * (total - base)
                for _ in range(rest):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        done += count
        width *= 2
    if done == steps:
        return state, total
    return None


def solve(nxt, cost, queries):
    m = len(queries)
    if not m:
        return ()
    n = len(nxt)
    answers = [None] * m
    heads = None
    roots = []
    shortest = n
    # Permit slightly longer direct walks when an index would require
    # many entries per query. Total direct work is at most max(8*m, n).
    direct_limit = min(128, max(8, n // m))
    # A lone walk always reaches a full lap by the end of a block of
    # width at least n. Multiple probes together spend at most n//16
    # steps before skipping any laps or finishing their residual steps.
    budget = 4 * n if m == 1 else n // (16 * m)

    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = (start, 0)
            continue
        if nxt[start] == start:
            answers[i] = (start, steps * cost[start])
            continue
        if steps == 1:
            answers[i] = (nxt[start], cost[start])
            continue
        if steps <= direct_limit:
            total = 0
            state = start
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            answers[i] = (state, total)
            continue
        if budget >= 16:
            answer = _probe(nxt, cost, start, steps, min(steps, budget))
            if answer is not None:
                answers[i] = answer
                continue

        if steps < shortest:
            shortest = steps
        if heads is None:
            heads = [None] * n
            child = [-1] * n
            sibling = [-1] * n

        # None means unseen. A negative integer marks the walk that
        # discovered this state. Nonnegative heads are query indices.
        previous = heads[start]
        if previous is None:
            marker = ~i
            heads[start] = marker
            state = start
            parent = nxt[state]
            while heads[parent] is None:
                heads[parent] = marker
                child[parent] = state
                state = parent
                parent = nxt[state]
            if heads[parent] == marker:
                # Omit the closing edge. This component is now a tree.
                roots.append(state)
            else:
                # The entire suffix from parent has already been linked.
                sibling[state] = child[parent]
                child[parent] = state
            previous = -1
        # Pending answers double as links between requests at one state.
        answers[i] = previous
        heads[start] = i

    if heads is None:
        return tuple(answers)

    # Depth is at most n-1. Any target reached before crossing the
    # omitted edge has depth at most n-1-shortest.
    keep = n - shortest
    path = [0] * keep
    prefix = [0] * keep
    pending = []
    for root in roots:
        # Forward costs on the cycle, beginning at the omitted edge.
        cycle = [root]
        charges = [0]
        lap = cost[root]
        state = nxt[root]
        while state != root:
            cycle.append(state)
            charges.append(lap)
            lap += cost[state]
            state = nxt[state]
        period = len(cycle)

        # Traverse the reversed tree. At each retained depth d, prefix[d]
        # is the charge from path[d] up to, but excluding, the root.
        depth = total = 0
        while True:
            if depth < keep:
                path[depth] = state
                prefix[depth] = total
            i = heads[state]
            while i >= 0:
                target = depth - queries[i][1]
                if target >= 0:
                    answer = (path[target], total - prefix[target])
                elif period == 1:
                    answer = (root, total - target * lap)
                else:
                    laps, offset = divmod(-target, period)
                    answer = (cycle[offset], total + laps * lap + charges[offset])
                previous = answers[i]
                answers[i] = answer
                i = previous

            other = sibling[state]
            below = child[state]
            # Siblings have the same parent, so swapping their first
            # charges gives the next total without reading a deep prefix.
            if other >= 0:
                alternate = total - cost[state] + cost[other]
                if below < 0:
                    state, total = other, alternate
                    continue
                pending.append((other, depth, alternate))
            if below >= 0:
                state = below
                depth += 1
                total += cost[state]
            elif pending:
                state, depth, total = pending.pop()
            else:
                break

    return tuple(answers)

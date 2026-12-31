"""Batch deterministic walks with signed departure costs."""


def _orbit(nxt, cost, queries, answers, start, index, budget):
    """Try one start without allocating tables for the whole graph."""
    longest = queries[index][1]
    other = answers[index]
    while other is not None and longest <= budget:
        steps = queries[other][1]
        if steps > longest:
            longest = steps
        other = answers[other]

    positions = {start: 0}
    states = [start]
    sums = [0]
    x = start
    total = 0
    for used in range(1, min(budget, longest) + 1):
        total += cost[x]
        x = nxt[x]
        states.append(x)
        sums.append(total)
        entry = positions.get(x)
        if entry is not None:
            period = used - entry
            lap = total - sums[entry]
            break
        positions[x] = used
    else:
        if longest > budget:
            # No answers have been committed for this group.
            return 0

    last_steps = -1
    while index is not None:
        steps = queries[index][1]
        previous = answers[index]
        if steps != last_steps:
            if steps <= used:
                answer = states[steps], sums[steps]
            else:
                # Only closing a cycle can complete a group before its
                # longest request. Otherwise the probe returned above.
                laps, offset = divmod(steps - entry, period)
                pos = entry + offset
                answer = states[pos], sums[pos] + laps * lap
            last_steps = steps
        answers[index] = answer
        index = previous
    return used


def _forest(nxt, cost, queries, answers, heads):
    n = len(nxt)
    owner = [-1] * n
    child = [-1] * n
    sibling = [-1] * n
    roots = []
    for start in heads:
        if owner[start] != -1:
            continue
        x = start
        prev = -1
        while owner[x] == -1:
            owner[x] = start
            child[x] = prev
            prev, x = x, nxt[x]
        if owner[x] == start:
            # A fresh cycle. Cut the edge from prev back to x, leaving
            # a reverse tree whose root is the last state before the cut.
            roots.append(prev)
        else:
            # An older suffix already runs from x to a cut.
            sibling[prev] = child[x]
            child[x] = prev

    # One pair of buffers holds the forward cycle followed by the active
    # tail in reverse. These vertices are disjoint, so n slots suffice.
    path = owner
    sums = [0] * n
    pending = []
    for root in roots:
        x = nxt[root]
        period = 0
        lap = 0
        while True:
            path[period] = x
            sums[period] = lap
            lap += cost[x]
            period += 1
            if x == root:
                break
            x = nxt[x]

        # Each cycle vertex owns its incoming trees. The preceding cycle
        # vertex is the last child in its list, except at the cut.
        stop = -1
        base = period - 1
        for origin in range(period):
            x = path[origin]
            depth = 0
            # Subtract this prefix once. A tail difference cancels it.
            # A walk reaching the cycle adds its final prefix below.
            total = -sums[origin]
            while True:
                index = heads.get(x)
                last_steps = -1
                while index is not None:
                    steps = queries[index][1]
                    previous = answers[index]
                    if steps != last_steps:
                        if steps < depth:
                            dest = base + depth - steps
                            answer = path[dest], total - sums[dest]
                        else:
                            laps, offset = divmod(origin + steps - depth, period)
                            answer = path[offset], total + laps * lap + sums[offset]
                        last_steps = steps
                    answers[index] = answer
                    index = previous

                first = child[x]
                if first == -1 or first == stop:
                    if not pending:
                        break
                    x, depth, total = pending.pop()
                else:
                    x = first
                    depth += 1
                peer = sibling[x]
                if peer != -1 and peer != stop:
                    # Save the parent's total. The deferred sibling will
                    # overwrite this depth only after the subtree finishes.
                    pending.append((peer, depth, total))
                total += cost[x]
                path[base + depth] = x
                sums[base + depth] = total
            stop = path[origin]


def solve(nxt, cost, queries):
    """Return the final state and total cost for each request in input order."""
    if not queries:
        return ()
    n, count = len(nxt), len(queries)
    answers = [None] * count
    # Spend at most one extra graph pass on short sparse jobs.
    short = 8 if n <= 8 * count else min(32, n // count)
    heads = {}
    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = queries[i]
            continue
        second = nxt[start]
        if steps == 1:
            answers[i] = second, cost[start]
        elif second == start:
            answers[i] = start, steps * cost[start]
        elif steps == 2:
            answers[i] = nxt[second], cost[start] + cost[second]
        elif steps <= short:
            x = second
            total = cost[start]
            for _ in range(steps - 1):
                total += cost[x]
                x = nxt[x]
            answers[i] = x, total
        elif nxt[second] == start:
            pairs, extra = divmod(steps, 2)
            total = pairs * (cost[start] + cost[second])
            answers[i] = (second, total + cost[start]) if extra else (start, total)
        else:
            # Until filled, answer slots link requests with the same start.
            answers[i] = heads.get(start)
            heads[start] = i

    if heads:
        # A single orbit always closes within n transitions. Limit repeated
        # exploration for sparse batches, then let the forest share suffixes.
        if len(heads) == 1 or 64 * len(heads) <= n:
            budget = n if len(heads) == 1 else n // 16
            while heads and budget:
                start, index = heads.popitem()
                used = _orbit(nxt, cost, queries, answers, start, index, budget)
                if not used:
                    heads[start] = index
                    break
                budget -= used
        if heads:
            _forest(nxt, cost, queries, answers, heads)
    return tuple(answers)

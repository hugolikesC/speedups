"""Exact walks with a bounded direct path and an offline reverse forest."""


def _isolated(nxt, cost, state, steps, max_block=None):
    """Check for a complete lap in successively doubled blocks."""
    total = 0
    span = 1
    while steps:
        if max_block is not None and span > max_block:
            return None
        anchor = state
        base = total
        count = min(span, steps)
        for length in range(1, count + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                laps, left = divmod(steps - length, length)
                total += laps * (total - base)
                for _ in range(left):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= count
        span *= 2
    return state, total


def solve(nxt, cost, queries):
    """Return the destination and signed cost for each ordered request."""
    m = len(queries)
    if not m:
        return ()
    n = len(nxt)
    budget = max(8, n // m)
    answers = [None] * m
    pending = None

    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = queries[i]
            continue
        second = nxt[start]
        if steps == 1:
            answers[i] = second, cost[start]
            continue
        if second == start:
            answers[i] = start, steps * cost[start]
            continue
        if nxt[second] == start:
            laps, odd = divmod(steps, 2)
            total = laps * (cost[start] + cost[second])
            answers[i] = (second, total + cost[start]) if odd else (start, total)
            continue
        if steps <= budget or m <= 2:
            if steps <= 64:
                state = start
                total = 0
                for _ in range(steps):
                    total += cost[state]
                    state = nxt[state]
                answers[i] = state, total
            else:
                answers[i] = _isolated(nxt, cost, start, steps)
            continue

        # Sparse starts can lie on tiny orbits in an otherwise large graph.
        # Give each a small fraction of its share of the linear work budget.
        if pending is None:
            if budget >= 128:
                result = _isolated(nxt, cost, start, steps, budget // 32)
                if result is not None:
                    answers[i] = result
                    continue
            pending = [None] * n
            child = [n] * n
            link = [None] * n
            cycles = []

        # Temporarily use unanswered slots as links between requests at a state.
        answers[i] = pending[start]
        pending[start] = i
        if link[start] is not None:
            continue

        # Unseen states have no link. A negative link encodes the current
        # path position. Completed links are sibling indices or the sentinel n.
        path = []
        state = start
        while link[state] is None:
            link[state] = ~len(path)
            path.append(state)
            state = nxt[state]

        if link[state] < 0:
            cut = ~link[state]
            cycle = path[cut:] if cut else path
            cycles.append(cycle)
            for node in cycle:
                link[node] = n
        else:
            cut = len(path)

        # Reverse only the edges outside cycles. Previously discovered
        # branches stay attached when another path reaches the same parent.
        for j in range(cut):
            node = path[j]
            parent = nxt[node]
            link[node] = child[parent]
            child[parent] = node

    if pending is None:
        return tuple(answers)

    ancestors = []
    charges = []
    for cycle in cycles:
        prefix = [0]
        for node in cycle:
            prefix.append(prefix[-1] + cost[node])
        period = len(cycle)
        lap_cost = prefix[-1]
        for offset, root in enumerate(cycle):
            if pending[root] is None and child[root] == n:
                continue
            state = root
            depth = total = 0
            while True:
                # total pays for the tail from state up to but excluding root.
                request = pending[state]
                while request is not None:
                    steps = queries[request][1]
                    following = answers[request]
                    if steps <= depth:
                        level = depth - steps
                        answers[request] = ancestors[level], total - charges[level]
                    else:
                        laps, end = divmod(offset + steps - depth, period)
                        paid = total + laps * lap_cost + prefix[end] - prefix[offset]
                        answers[request] = cycle[end], paid
                    request = following

                # Pop completed branches. Each reverse edge is removed at
                # descent, so backtracking never answers a request twice.
                while child[state] == n and depth:
                    state = ancestors.pop()
                    total = charges.pop()
                    depth -= 1
                branch = child[state]
                if branch == n:
                    break
                child[state] = link[branch]
                ancestors.append(state)
                charges.append(total)
                depth += 1
                state = branch
                total += cost[state]

    return tuple(answers)

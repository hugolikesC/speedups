"""Offline exact walks on a directed graph with one successor per state."""


def _probe(nxt, cost, start, steps, budget):
    """Finish a sparse walk locally if its orbit fits the visit budget."""
    seen = {}
    states = []
    sums = []
    node = start
    total = 0
    while steps and node not in seen:
        if not budget:
            return None
        seen[node] = len(states)
        states.append(node)
        sums.append(total)
        total += cost[node]
        node = nxt[node]
        steps -= 1
        budget -= 1
    if not steps:
        return node, total
    entry = seen[node]
    turns, extra = divmod(steps, len(states) - entry)
    target = entry + extra
    return states[target], sums[target] + (turns + 1) * (total - sums[entry])


def solve(nxt, cost, queries):
    """Return (final state, cost of departed states) for each ordered query."""
    m = len(queries)
    if not m:
        return ()
    n = len(nxt)
    if n == 1:
        charge = cost[0]
        return tuple((0, steps * charge) for _, steps in queries)

    # Allow at most n extra literal steps across a sparse batch. Cap the
    # allowance so short cycles do not turn into long literal walks.
    share = n // m
    direct_limit = min(32, max(6, share))
    # Even overlapping local probes together record at most n states.
    budget = n if m == 1 else share // 4
    if m > 1 and budget < 8:
        budget = 0
    answers = [None] * m
    roots = []
    owner = None
    for index, (start, steps) in enumerate(queries):
        if steps <= direct_limit:
            if not steps:
                answers[index] = start, 0
            elif steps == 1:
                answers[index] = nxt[start], cost[start]
            else:
                node, total = start, 0
                for _ in range(steps):
                    total += cost[node]
                    node = nxt[node]
                answers[index] = node, total
            continue
        if nxt[start] == start:
            answers[index] = start, steps * cost[start]
            continue
        if budget:
            answer = _probe(nxt, cost, start, steps, budget)
            if answer is not None:
                answers[index] = answer
                continue
            budget = 0
        if owner is None:
            owner = [-1] * n
            child = [-1] * n
            sibling = [-1] * n
            pending = [-1] * n

        # Unfilled answer slots double as links between same-start queries.
        answers[index] = pending[start]
        pending[start] = index
        if owner[start] != -1:
            continue
        previous = -1
        node = start
        while owner[node] == -1:
            owner[node] = start
            child[node] = previous
            previous = node
            node = nxt[node]
        if owner[node] == start:
            # This discovery path closed a cycle. Cut just its last edge.
            roots.append(previous)
        else:
            # This path reached an existing tree. Splice it in as a child.
            sibling[previous] = child[node]
            child[node] = previous

    if owner is None:
        return tuple(answers)

    path = owner  # Discovery tags are dead. Reuse their storage for the DFS.
    to_root = [0] * n
    branches = []
    for root in roots:
        # Offsets start at the cut. A prefix excludes its destination.
        cycle = [root]
        prefix = [0]
        lap = cost[root]
        node = nxt[root]
        while node != root:
            cycle.append(node)
            prefix.append(lap)
            lap += cost[node]
            node = nxt[node]
        period = len(cycle)

        node, depth, total = root, 0, 0
        while True:
            path[depth] = node
            to_root[depth] = total
            index = pending[node]
            while index != -1:
                link = answers[index]
                left = queries[index][1] - depth
                if left <= 0:
                    at = -left
                    answers[index] = path[at], total - to_root[at]
                elif period == 1:
                    answers[index] = root, total + left * lap
                else:
                    turns, at = divmod(left, period)
                    answers[index] = cycle[at], total + turns * lap + prefix[at]
                index = link

            # Save only alternatives at forks. The stack prefix above a
            # resumed child is still valid, even after a very deep descent.
            node = child[node]
            if node != -1:
                depth += 1
            elif branches:
                node, depth = branches.pop()
            else:
                break
            other = sibling[node]
            if other != -1:
                branches.append((other, depth))
            total = to_root[depth - 1] + cost[node]

    return tuple(answers)

"""Answer deterministic walks using only the transitions needed by this batch."""


def _orbits(nxt, cost, queries, waiting, answers, budget):
    """Trace a few short or isolated walks without allocating state arrays."""
    for start in tuple(waiting):
        if not budget:
            return
        i = waiting[start]
        limit = queries[i][1]
        if answers[i] is None and limit <= 32 and limit <= budget and limit <= len(nxt):
            total = 0
            x = start
            for _ in range(limit):
                total += cost[x]
                x = nxt[x]
            answers[i] = x, total
            budget -= limit
            del waiting[start]
            continue

        stop = min(limit, budget)
        position = {}
        path = []
        prefix = [0]
        x = start
        while len(path) < stop and x not in position:
            position[x] = len(path)
            path.append(x)
            prefix.append(prefix[-1] + cost[x])
            x = nxt[x]
        length = len(path)
        path.append(x)
        if length < limit:
            if x not in position:
                # Preserve the entire unanswered group for the shared forest.
                return
            entry = position[x]
            period = length - entry
            lap = prefix[-1] - prefix[entry]
        while i is not None:
            after = answers[i]
            steps = queries[i][1]
            if steps <= length:
                answers[i] = path[steps], prefix[steps]
            else:
                turns, offset = divmod(steps - entry, period)
                target = entry + offset
                answers[i] = path[target], prefix[target] + turns * lap
            i = after
        budget -= length
        del waiting[start]


def _frontier(x, jump, span):
    """Skip exposed edges, halving the path and preserving its exact length."""
    distance = 0
    while True:
        y = jump[x]
        if y == -1:
            return x, distance
        if y < 0:
            return -2, 0
        z = jump[y]
        if z >= 0:
            jump[x] = z
            span[x] += span[y]
            y = z
        elif z < -1:
            jump[x] = -2
            return -2, 0
        distance += span[x]
        x = y


def _forest(nxt, queries, waiting, child, sibling):
    """Cut the last edge of each cycle. All other live edges are reversed."""
    n = len(nxt)
    # -1 denotes an unexposed outgoing edge. Smaller values mark a walk
    # known to reach a cycle. Other entries jump toward an open endpoint.
    jump = [-1] * n
    cycles = []
    partial = False
    for start, i in waiting.items():
        if jump[start] != -1:
            continue
        if queries[i][1] < n:
            partial = True
            continue
        # At least n steps guarantee a repeat. A per-walk tag identifies
        # closure without distance tracking or a second scan of the path.
        tag = -2 - start
        x = start
        while True:
            jump[x] = tag
            y = nxt[x]
            if jump[y] == tag:
                cycles.append(x)
                break
            sibling[x] = child[y]
            child[y] = x
            if jump[y] != -1:
                break
            x = y
    if not partial:
        return cycles, ()

    span = [1] * n
    stops = []
    for x, i in waiting.items():
        if jump[x] < -1:
            continue
        remaining = queries[i][1]
        if jump[x] >= 0:
            x, covered = _frontier(x, jump, span)
            if x < 0 or covered >= remaining:
                continue
            remaining -= covered

        # x is the first state still needing an outgoing edge. Jump links
        # may bypass a shared suffix, but child and sibling keep every edge.
        while True:
            y = nxt[x]
            if jump[y] == -1:
                end, extra = y, 0
            else:
                end, extra = _frontier(y, jump, span)
            if end == x:
                jump[x] = -2
                cycles.append(x)
                break
            sibling[x] = child[y]
            child[y] = x
            jump[x] = end
            if end < 0:
                break
            span[x] = extra + 1
            remaining -= extra + 1
            if remaining <= 0:
                stops.append(end)
                break
            x = end

    # A later walk may have extended or closed an earlier endpoint.
    roots = []
    for x in stops:
        if jump[x] == -1:
            roots.append(x)
            jump[x] = -2
    return cycles, roots


def _answer_tree(root, cyclic, nxt, cost, queries, waiting, answers, child, sibling):
    if cyclic:
        # The omitted edge goes from root to the first state in this list.
        cycle = []
        before = []
        lap = 0
        x = nxt[root]
        while True:
            cycle.append(x)
            before.append(lap)
            lap += cost[x]
            if x == root:
                break
            x = nxt[x]
        period = len(cycle)

    path = []
    prefix = []
    branches = []
    x = root
    total = 0
    lookup = waiting.get
    while True:
        if sibling[x] >= 0:
            branches.append((sibling[x], len(path)))
        path.append(x)
        total += cost[x]
        prefix.append(total)
        i = lookup(x)
        while i is not None:
            after = answers[i]
            steps = queries[i][1]
            if steps < len(path):
                target = len(path) - 1 - steps
                answers[i] = path[target], total - prefix[target]
            else:
                # Only a cycle can extend past the root. The sum through
                # the root already pays for traversing the omitted edge.
                turns, offset = divmod(steps - len(path), period)
                answers[i] = cycle[offset], total + turns * lap + before[offset]
            i = after

        x = child[x]
        if x >= 0:
            continue
        if not branches:
            return
        x, depth = branches.pop()
        del path[depth:]
        del prefix[depth:]
        total = prefix[-1]


def solve(nxt, cost, queries):
    """Return the final state and signed cost of each walk in input order."""
    if not queries:
        return ()
    answers = [None] * len(queries)
    waiting = {}
    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = queries[i]
            continue
        y = nxt[start]
        if steps == 1:
            answers[i] = y, cost[start]
        elif y == start:
            answers[i] = start, steps * cost[start]
        elif steps <= 6:
            total = cost[start]
            for _ in range(steps - 1):
                total += cost[y]
                y = nxt[y]
            answers[i] = y, total
        elif nxt[y] == start:
            total = (steps // 2) * (cost[start] + cost[y])
            if steps & 1:
                answers[i] = y, total + cost[start]
            else:
                answers[i] = start, total
        else:
            # Reuse pending output slots as links between query indices.
            # The longest request for each start stays at the head.
            head = waiting.get(start)
            if head is None or steps > queries[head][1]:
                answers[i] = head
                waiting[start] = i
            else:
                answers[i] = answers[head]
                answers[head] = i
    if not waiting:
        return tuple(answers)

    n = len(nxt)
    # Charge sparse walks for the states actually visited. A short cycle
    # costs little here even when the requested horizon is enormous.
    if len(waiting) <= 2 or len(waiting) * 64 < n:
        budget = 2 * n if len(waiting) <= 2 else n // 8
        _orbits(nxt, cost, queries, waiting, answers, budget)
    if waiting:
        child = [-1] * n
        sibling = [-1] * n
        cycles, roots = _forest(nxt, queries, waiting, child, sibling)
        for root in cycles:
            _answer_tree(root, True, nxt, cost, queries, waiting, answers, child, sibling)
        for root in roots:
            _answer_tree(root, False, nxt, cost, queries, waiting, answers, child, sibling)
    return tuple(answers)

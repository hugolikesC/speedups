"""Exact cost and final state for batches of deterministic walks."""


def _orbit(nxt, cost, queries, pending, answers):
    """Try one extensible orbit at a time and bound the discarded work."""
    left = len(nxt) // 4
    position = {}
    path = []
    prefix = [0]
    end = -1
    entry = -1
    for j, i in enumerate(pending):
        x, steps = queries[i]
        start = position.get(x, -1)
        if start < 0:
            if x != end:
                left -= len(path)
                if left < 0:
                    return j
                position = {}
                path = []
                prefix = [0]
                end = x
                entry = -1
            start = len(path)
        target = start + steps
        if entry < 0 and target > len(path):
            while len(path) < target and end not in position:
                position[end] = len(path)
                path.append(end)
                prefix.append(prefix[-1] + cost[end])
                end = nxt[end]
            entry = position.get(end, -1)
        if target <= len(path):
            state = path[target] if target < len(path) else end
            answers[i] = (state, prefix[target] - prefix[start])
        else:
            laps, offset = divmod(target - entry, len(path) - entry)
            dest = entry + offset
            charge = laps * (prefix[-1] - prefix[entry]) + prefix[dest] - prefix[start]
            answers[i] = (path[dest], charge)
    return len(pending)


def _forest(nxt, cost, queries, pending, answers):
    """Cut one edge of every reachable cycle and walk the trees in reverse."""
    n = len(nxt)
    first = [-1] * n
    sibling = [-1] * n
    request = [-1] * n
    owner = [-1] * n
    roots = []

    for i in pending:
        start = queries[i][0]
        # Until filled, answer slots are links in each state's request list.
        answers[i] = request[start]
        request[start] = i
        if owner[start] != -1:
            continue
        x = start
        while owner[x] == -1:
            owner[x] = start
            parent = nxt[x]
            sibling[x] = first[parent]
            first[parent] = x
            x = parent
        if owner[x] == start:
            # Our last inserted arc closed a cycle. Remove just that arc.
            root = first[x]
            first[x] = sibling[root]
            sibling[root] = -1
            roots.append(root)
    del owner
    pending.clear()

    for root in roots:
        path = []
        prefix = []
        branches = []
        period = 0
        fixed = cost[root] if nxt[root] == root else None
        x = root
        total = 0
        while True:
            depth = len(path)
            path.append(x)
            prefix.append(total)
            i = request[x]
            while i != -1:
                link = answers[i]
                extra = queries[i][1] - depth
                if extra <= 0:
                    dest = -extra
                    answers[i] = (path[dest], total - prefix[dest])
                elif fixed is not None:
                    answers[i] = (root, total + extra * fixed)
                else:
                    if not period:
                        # Only build a lap when some walk goes beyond the cut.
                        cycle = [root]
                        charges = [0]
                        lap = cost[root]
                        y = nxt[root]
                        while y != root:
                            cycle.append(y)
                            charges.append(lap)
                            lap += cost[y]
                            y = nxt[y]
                        period = len(cycle)
                    if extra < period:
                        answers[i] = (cycle[extra], total + charges[extra])
                    else:
                        laps, offset = divmod(extra, period)
                        answers[i] = (cycle[offset], total + laps * lap + charges[offset])
                i = link

            other = sibling[x]
            if other != -1:
                branches.append((other, depth))
            child = first[x]
            if child != -1:
                x = child
                total += cost[x]
            elif branches:
                x, keep = branches.pop()
                del path[keep:]
                del prefix[keep:]
                total = prefix[-1] + cost[x]
            else:
                break


def solve(nxt, cost, queries):
    """Return ordered (state, charge) pairs with no retained index."""
    answers = [None] * len(queries)
    pending = []
    for i, (start, steps) in enumerate(queries):
        if not steps:
            answers[i] = (start, 0)
            continue
        y = nxt[start]
        if y == start:
            answers[i] = (start, steps * cost[start])
        elif steps == 1:
            answers[i] = (y, cost[start])
        elif nxt[y] == start:
            laps, odd = divmod(steps, 2)
            amount = laps * (cost[start] + cost[y])
            answers[i] = (y, amount + cost[start]) if odd else (start, amount)
        elif steps <= 8:
            x, total = y, cost[start]
            for _ in range(steps - 1):
                total += cost[x]
                x = nxt[x]
            answers[i] = (x, total)
        else:
            pending.append(i)
    if pending:
        if len(pending) <= 4 or 16 * len(pending) <= len(nxt):
            done = _orbit(nxt, cost, queries, pending, answers)
            del pending[:done]
        if pending:
            _forest(nxt, cost, queries, pending, answers)
    return tuple(answers)

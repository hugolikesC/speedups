"""Exact costs and endpoints of batched walks through a functional graph."""


def _orbit(nxt, cost, queries, answers, start, index, goal, budget):
    """Resolve a group or leave all its links intact if the path is too long."""
    limit = min(goal, budget)
    positions = {}
    path = []
    prefix = [0]
    x = start
    while len(path) < limit and x not in positions:
        positions[x] = len(path)
        path.append(x)
        prefix.append(prefix[-1] + cost[x])
        x = nxt[x]
    length = len(path)
    path.append(x)
    if length < goal:
        first = positions.get(x)
        if first is None:
            return False
        period = length - first
        gain = prefix[length] - prefix[first]
    while index >= 0:
        prev = answers[index]
        steps = queries[index][1]
        if steps <= length:
            answers[index] = path[steps], prefix[steps]
        else:
            turns, rest = divmod(steps - first, period)
            end = first + rest
            answers[index] = path[end], prefix[end] + turns * gain
        index = prev
    return True


def _forest(nxt, cost, queries, answers, pending):
    """Cut one outgoing edge per cycle and visit the reversed trees."""
    size = len(nxt)
    seen = [-1] * size
    first_child = [-1] * size
    sibling = [-1] * size
    roots = []
    for start in pending:
        if seen[start] >= 0:
            continue
        x = start
        while seen[x] < 0:
            seen[x] = start
            parent = nxt[x]
            # A mark from this walk closes a cycle. Leave x as a root.
            # An older mark joins an already discovered component.
            if seen[parent] == start:
                roots.append(x)
                break
            sibling[x] = first_child[parent]
            first_child[parent] = x
            x = parent
    del seen

    lookup = pending.get
    for root in roots:
        # The cut edge leads back around this cycle in forward order.
        ring = [root]
        prefix = [0]
        gain = cost[root]
        x = nxt[root]
        while x != root:
            ring.append(x)
            prefix.append(gain)
            gain += cost[x]
            x = nxt[x]
        period = len(ring)

        # path[d] is d steps from root. sums[d] charges those steps,
        # excluding the root's own outgoing edge. Reuse slots after a fork.
        path = [root]
        sums = [0]
        forks = []
        x = root
        depth = total = 0
        while True:
            index = lookup(x, -1)
            while index >= 0:
                prev = answers[index]
                remaining = queries[index][1] - depth
                if remaining <= 0:
                    end = -remaining
                    answers[index] = path[end], total - sums[end]
                elif period == 1:
                    answers[index] = root, total + remaining * gain
                else:
                    turns, phase = divmod(remaining, period)
                    answers[index] = ring[phase], total + turns * gain + prefix[phase]
                index = prev

            child = first_child[x]
            other = sibling[x]
            if child >= 0:
                if other >= 0:
                    forks.append((other, depth))
                x = child
                depth += 1
            elif other >= 0:
                x = other
            elif forks:
                x, depth = forks.pop()
            else:
                break
            total = sums[depth - 1] + cost[x]
            if depth == len(path):
                path.append(x)
                sums.append(total)
            else:
                path[depth] = x
                sums[depth] = total


def solve(nxt, cost, queries):
    """Return one (state, cost) pair per query in the original order."""
    if not queries:
        return ()
    size = len(nxt)
    short = min(64, max(8, size // len(queries)))
    answers = [None] * len(queries)
    pending = {}
    longest = 0
    for i, (x, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = x, 0
        elif steps == 1:
            answers[i] = nxt[x], cost[x]
        elif nxt[x] == x:
            answers[i] = x, steps * cost[x]
        elif steps <= short:
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            answers[i] = x, total
        else:
            # Pending slots double as links between queries at this state.
            answers[i] = pending.get(x, -1)
            pending[x] = i
            if steps > longest:
                longest = steps

    if pending:
        # If all separate walks fit in one graph's worth of work, finish
        # them locally. Otherwise spend at most one eighth of that budget
        # looking for short cycles before switching to the shared forest.
        # A single remaining start can always finish in one orbit.
        groups = len(pending)
        quota = size // groups
        budget = longest if groups == 1 or longest <= quota else quota // 8
        if budget >= 8:
            while pending:
                start, index = pending.popitem()
                goal = longest
                if groups > 1:
                    # A distant query in another group need not extend this path.
                    goal = queries[index][1]
                    prev = answers[index]
                    while prev >= 0 and goal < longest:
                        steps = queries[prev][1]
                        if steps > goal:
                            goal = steps
                        prev = answers[prev]
                cap = budget if pending else goal
                if not _orbit(nxt, cost, queries, answers, start, index, goal, cap):
                    pending[start] = index
                    break
        if pending:
            _forest(nxt, cost, queries, answers, pending)
    return tuple(answers)

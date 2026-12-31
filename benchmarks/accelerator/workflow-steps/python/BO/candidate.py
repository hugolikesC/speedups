"""Batch deterministic walks using first visits and shared route suffixes."""


def _isolated(nxt, cost, state, steps):
    """Double each search window and detect a return to its first state."""
    total = 0
    width = 1
    while steps:
        anchor = state
        before = total
        count = min(steps, width)
        for taken in range(1, count + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                turns, remainder = divmod(steps - taken, taken)
                total += turns * (total - before)
                for _ in range(remainder):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= count
        width *= 2
    return state, total


def _crossings(nxt, where, order, prefix, routes, pending, answers):
    """Resolve endpoints in earlier branches by depth from the common trunk."""
    # A route is identified by the exclusive end of its discovery interval.
    # Link only routes needed by deferred requests. Group children at their
    # exact junction position. Zero terminates a list, None marks an unlinked
    # route. Each branch has a single parent in an earlier discovery interval.
    length = len(order)
    child = [0] * length
    sibling = [None] * (length + 1)
    stack = []
    for end in pending:
        while sibling[end] is None:
            junction = where[nxt[order[end - 1]]]
            parent = routes[junction]
            if parent[1] == parent[6]:  # parent is a trunk
                sibling[end] = 0
                stack.append(end)
                break
            sibling[end] = child[junction]
            child[junction] = end
            end = parent[1]

    # Push junctions in increasing depth so the deepest is processed first.
    # A branch joining at depth h writes only depths above h. Later siblings
    # need ancestor positions at depths at most h, which therefore survive.
    active = [0] * length
    while stack:
        end = stack.pop()
        first, _, boundary, _, _, _, _, _ = routes[end - 1]
        for pos in range(end - 1, first - 1, -1):
            active[boundary - pos] = pos
            branch = child[pos]
            while branch:
                stack.append(branch)
                branch = sibling[branch]
        request = pending.get(end)
        while request is not None:
            depth, balance, earlier = answers[request]
            pos = active[depth]
            answers[request] = order[pos], balance - routes[pos][3] + prefix[pos]
            request = earlier


def solve(nxt, cost, queries):
    """Return the next state and exact accumulated cost for every walk."""
    m = len(queries)
    if not m:
        return ()
    if m == 1:
        start, steps = queries[0]
        if not steps:
            return queries
        if steps == 1:
            return ((nxt[start], cost[start]),)
        return (_isolated(nxt, cost, start, steps),)

    n = len(nxt)
    # The isolated path spends at most n/8 transitions across the batch.
    # Small constant walks never require an index, even for a dense batch.
    allowance = n // (8 * m)
    short = max(4, min(24, allowance))
    sparse = 64 * m < n
    where = None
    order = []
    prefix = []
    routes = []
    answers = [None] * m
    pending = {}
    for request, (start, steps) in enumerate(queries):
        if steps <= short:
            if steps == 0:
                answers[request] = queries[request]
                continue
            if steps == 1:
                answers[request] = nxt[start], cost[start]
                continue
            state, total = start, 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            answers[request] = state, total
            continue
        if nxt[start] == start:
            answers[request] = start, cost[start] * steps
            continue
        if where is None:
            pos = None
        else:
            pos = where.get(start) if sparse else where[start]
        if pos is not None:
            debit = prefix[pos]
        else:
            if steps <= allowance:
                answers[request] = _isolated(nxt, cost, start, steps)
                continue
            if where is None:
                where = {} if sparse else [None] * n
            state = nxt[start]
            pos = where.get(state) if sparse else where[state]
            if pos is not None:
                # A one-state entrance can use its successor's route directly.
                # Charge the entrance here and avoid building a new descriptor.
                steps -= 1
                debit = prefix[pos] - cost[start]

        if pos is None:
            # Record unseen states contiguously, resetting the prefix cost
            # at each new route. Stop on a repeat or a previously known suffix.
            pos = len(order)
            debit = 0
            where[start] = pos
            order.append(start)
            prefix.append(0)
            running, hit = cost[start], None
            while hit is None:
                where[state] = len(order)
                order.append(state)
                prefix.append(running)
                running += cost[state]
                state = nxt[state]
                hit = where.get(state) if sparse else where[state]
            end = len(order)
            if hit >= pos:
                # This first route, the trunk, contains a tail and one cycle.
                boundary, gain, entry = end, running, hit
                cycle, limit, lap = hit, end, running - prefix[hit]
            else:
                _, stop, bound, accum, entry, cycle, limit, lap = routes[hit]
                if stop == limit:
                    # The new branch joins the trunk directly.
                    boundary, gain, entry = end, running, hit
                else:
                    # From any position i in this branch the distance and
                    # cost to trunk entry are boundary-i and gain-prefix[i].
                    boundary = end + bound - hit
                    gain = running + accum - prefix[hit]
            route = (pos, end, boundary, gain, entry, cycle, limit, lap)
            routes.extend([route] * (end - pos))
        else:
            _, end, boundary, gain, entry, cycle, limit, lap = routes[pos]

        dest = pos + steps
        if dest < end:
            answers[request] = order[dest], prefix[dest] - debit
        elif dest >= boundary:
            # Reach the trunk, then skip any number of full turns at once.
            target = entry + dest - boundary
            total = gain - debit - prefix[entry]
            if target >= limit:
                turns, extra = divmod(target - cycle, limit - cycle)
                target = cycle + extra
                total += turns * lap
            answers[request] = order[target], total + prefix[target]
        else:
            # The target lies in a branch between this one and the trunk.
            # One-hop crossings need no further indexing.
            parent = where[nxt[order[end - 1]]]
            target = parent + dest - end
            if target < routes[parent][1]:
                total = gain - debit - routes[parent][3] + prefix[target]
                answers[request] = order[target], total
            else:
                # Thread pending queries through the unused output slots.
                answers[request] = boundary - dest, gain - debit, pending.get(end)
                pending[end] = request
    if pending:
        _crossings(nxt, where, order, prefix, routes, pending, answers)
    return tuple(answers)

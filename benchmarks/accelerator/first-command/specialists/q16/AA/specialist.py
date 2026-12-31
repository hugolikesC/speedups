"""Exact destinations and spark balances for repeating beacon routes."""


def _landing(nxt, info, skip, start, target):
    """Find an earlier tree depth without constructing a full doubling table."""
    # Cut the outgoing edge at depth one. Equal consecutive jump lengths
    # combine with one new edge into a jump of length 1, 3, 7, 15, ...
    if skip[start] < 0:
        pending = []
        p = start
        while skip[p] < 0:
            if info[p][0] == 1:
                skip[p] = p
                break
            pending.append(p)
            p = nxt[p]
        for v in reversed(pending):
            mid = skip[p]
            far = skip[mid]
            if info[p][0] - info[mid][0] == info[mid][0] - info[far][0]:
                skip[v] = far
            else:
                skip[v] = p
            p = v
    v = start
    while info[v][0] > target:
        jump = skip[v]
        v = jump if info[jump][0] >= target else nxt[v]
    return v


def solve(nxt, cost, queries):
    if not queries:
        return ()
    answers = []
    append = answers.append
    # The first request is the longest one in a generated preview batch.
    # Stop the shortcut safely if a caller reorders a mixed batch.
    if queries[0][1] <= 6:
        for i, (square, steps) in enumerate(queries):
            if steps > 6:
                queries = queries[i:]
                break
            if steps < 2:
                append((nxt[square], cost[square]) if steps else (square, 0))
                continue
            sparks = 0
            for _ in range(steps):
                sparks += cost[square]
                square = nxt[square]
            append((square, sparks))
        else:
            return tuple(answers)

    # Sparse previews avoid allocating a record slot for every board square.
    if len(queries) * 32 < len(nxt):
        info = {}
        lookup = info.get
    else:
        info = [None] * len(nxt)
        lookup = info.__getitem__
    skip = None
    previous = -1
    for start, steps in queries:
        if start != previous:
            previous = start
            record = lookup(start)
            if record is None:
                route = [start]
                info[start] = -1
                square = nxt[start]
                record = lookup(square)
                while record is None:
                    route.append(square)
                    info[square] = -len(route)
                    square = nxt[square]
                    record = lookup(square)
                if type(record) is int:
                    # A negative position belongs to this trace. Its suffix
                    # is the cycle, starting at the repeated square.
                    cycle = route[-record-1:]
                    depth = balance = 0
                else:
                    depth, balance, cycle = record
                for square in reversed(route):
                    depth += 1
                    balance += cost[square]
                    info[square] = depth, balance, cycle
                traced = len(route)
            else:
                depth, balance, cycle = record
                traced = 0
            period = len(cycle)
            lap = info[cycle[0]][1]

        if steps >= depth:
            turns, offset = divmod(steps - depth, period)
            end = cycle[offset]
            sparks = balance + (turns + 1) * lap - info[end][1]
        else:
            if steps < traced:
                end = route[steps]
            elif steps <= 16:
                end = start
                for _ in range(steps):
                    end = nxt[end]
            else:
                if skip is None:
                    skip = [-1] * len(nxt)
                end = _landing(nxt, info, skip, start, depth - steps)
            sparks = balance - info[end][1]
        append((end, sparks))
    return tuple(answers)

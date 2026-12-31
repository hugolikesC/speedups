"""One-call exact weighted walks on a functional graph."""


def _single(nxt, cost, state, steps):
    # Doubling windows eventually start on a cycle and span a full turn.
    total = 0
    window = 1
    while steps:
        checkpoint = state
        before = total
        length = min(window, steps)
        for i in range(length):
            total += cost[state]
            state = nxt[state]
            if state == checkpoint:
                period = i + 1
                turns, rest = divmod(steps - period, period)
                total += turns * (total - before)
                for _ in range(rest):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= length
        window *= 2
    return state, total


def _one_path(queries, first, answers, positions, nodes, prefix, base):
    # The first orbit covered the graph, so there can be no other joins.
    end = len(nodes)
    period = end - base
    turn = prefix[end] - prefix[base]
    for q in range(first, len(queries)):
        start, steps = queries[q]
        i = positions[start]
        target = i + steps
        if target < end:
            answers[q] = (nodes[target], prefix[target] - prefix[i])
        else:
            turns, rest = divmod(target - base, period)
            j = base + rest
            answers[q] = (nodes[j], turns * turn + prefix[j] - prefix[i])
    return tuple(answers)


def _finish(pending, queries, answers, nodes, prefix, routes):
    # Remove the closing edge of each cycle. A reversed segment belongs
    # under the exact vertex where its forward walk joined the older path.
    # Each first index doubles as the link to the next sibling segment.
    child = [-1] * len(nodes)
    sibling = [-1] * len(nodes)
    jobs = []
    first = 0
    while first < len(nodes):
        route = routes[first]
        end = route[0]
        join = route[1]
        if join >= first:
            jobs.append((first, 0))
        else:
            sibling[first] = child[join]
            child[join] = first
        first = end

    path = []
    while jobs:
        first, keep = jobs.pop()
        del path[keep:]
        end = routes[first][0]
        for i in range(end - 1, first - 1, -1):
            path.append(i)
            if i in pending:
                # prefix[i] - bias[i] is continuous across segment joins.
                offset = routes[i][6] - prefix[i]
                q = pending.pop(i)
                while q != -1:
                    following = answers[q]
                    j = path[-1 - queries[q][1]]
                    answers[q] = (nodes[j], prefix[j] - routes[j][6] + offset)
                    q = following
                if not pending:
                    return
            # LIFO visits deeper attachments first, while their
            # prefixes are still present on the path.
            a = child[i]
            while a != -1:
                jobs.append((a, len(path)))
                a = sibling[a]


def solve(nxt, cost, queries):
    """Return endpoints and costs, charging each departure exactly once."""
    m = len(queries)
    if not m:
        return ()
    if m == 1:
        return (_single(nxt, cost, *queries[0]),)
    n = len(nxt)
    if n == 1:
        unit = cost[0]
        return tuple((0, k * unit) for _, k in queries)

    answers = [None] * m
    # Short walks cost at most n + 4*m steps altogether. Avoid creating
    # a state index until a longer nontrivial walk actually needs one.
    direct_limit = max(4, n // m)
    positions = None
    nodes = []
    prefix = [0]
    routes = []
    pending = {}
    running = 0
    for q, (start, steps) in enumerate(queries):
        if not steps:
            answers[q] = (start, 0)
            continue
        if steps == 1:
            answers[q] = (nxt[start], cost[start])
            continue
        if nxt[start] == start:
            answers[q] = (start, steps * cost[start])
            continue
        if steps <= direct_limit:
            if steps > 64:
                answers[q] = _single(nxt, cost, start, steps)
            else:
                total = 0
                state = start
                for _ in range(steps):
                    total += cost[state]
                    state = nxt[state]
                answers[q] = (state, total)
            continue

        if positions is None:
            positions = [-1] * n
        i = positions[start]
        if i == -1:
            i = len(nodes)
            state = start
            while positions[state] == -1:
                positions[state] = len(nodes)
                nodes.append(state)
                running += cost[state]
                prefix.append(running)
                state = nxt[state]
            end = len(nodes)
            join = positions[state]
            if join >= i:
                # The cycle occupies the last part of this segment.
                base = gate = origin = join
                if i == 0 and end == n:
                    return _one_path(queries, q, answers, positions, nodes, prefix, base)
                period = end - base
                turn = running - prefix[base]
                bias = 0
            else:
                # A step beyond the last node continues at join. Translate
                # the cycle origin and prefix sum to the new coordinates.
                _, _, base, period, turn, old_gate, old_bias, old_origin = routes[join]
                shift = end - join
                # Entering halfway round the cycle moves the virtual
                # origin earlier, but never shortens the physical tail.
                origin = shift + old_origin
                gate = end if join >= old_gate else shift + old_gate
                bias = running - prefix[join] + old_bias
            route = (end, join, base, period, turn, gate, bias, origin)
            if end == i + 1:
                routes.append(route)
            else:
                routes.extend([route] * (end - i))
        else:
            end, join, base, period, turn, gate, bias, origin = routes[i]

        target = i + steps
        if target < end:
            answers[q] = (nodes[target], prefix[target] - prefix[i])
        elif target >= gate:
            turns, rest = divmod(target - origin, period)
            j = base + rest
            answers[q] = (nodes[j], turns * turn + prefix[j] - prefix[i] + bias)
        else:
            # A stop in the segment we joined needs two prefix differences.
            j = join + target - end
            if j < routes[join][0]:
                total = prefix[end] - prefix[i] + prefix[j] - prefix[join]
                answers[q] = (nodes[j], total)
            else:
                # While waiting, the output slot links requests at this node.
                answers[q] = pending.get(i, -1)
                pending[i] = q

    if pending:
        del positions
        _finish(pending, queries, answers, nodes, prefix, routes)
    return tuple(answers)

"""Exact weighted walks on a functional graph, with a call-local index."""


def _sparse(nxt, cost, queries):
    """Try bounded, independent prefixes for few distinct start states."""
    n = len(nxt)
    max_starts = n // 64
    walks = {}
    for start, steps in queries:
        if steps > walks.get(start, -1):
            walks[start] = steps
            if len(walks) > max_starts:
                return None

    # One orbit cannot repeat another orbit's work. Otherwise cap the
    # duplicated exploration before switching to the shared index.
    budget = n if len(walks) == 1 else max(32, n // 16)
    for start, limit in walks.items():
        seen = {}
        nodes = []
        sums = [0]
        x = start
        total = 0
        while len(nodes) < limit and x not in seen:
            if not budget:
                return None
            budget -= 1
            seen[x] = len(nodes)
            nodes.append(x)
            total += cost[x]
            sums.append(total)
            x = nxt[x]
        # The endpoint also covers a query with exactly the maximum length.
        end = len(nodes)
        nodes.append(x)
        cut = seen.get(x, end)
        walks[start] = nodes, sums, end, cut, total - sums[cut]

    result = []
    for start, steps in queries:
        nodes, sums, end, cut, lap = walks[start]
        if steps <= end:
            result.append((nodes[steps], sums[steps]))
        else:
            turns, offset = divmod(steps - cut, end - cut)
            at = cut + offset
            result.append((nodes[at], turns * lap + sums[at]))
    return tuple(result)


def _ancestors(nxt, queries, answers, waiting, position, nodes, sums, runs):
    """Resolve distant targets strictly inside an earlier tail."""
    size = len(nodes)
    first = [-1] * size
    sibling = [-1] * size
    stack = []
    for i, run in enumerate(runs):
        depth = run[1] - i
        if depth == 1:
            stack.append(i)
        elif depth > 1:
            parent = position[nxt[nodes[i]]]
            sibling[i] = first[parent]
            first[parent] = i

    # Iterative depth-first order keeps each shallower ancestor in path.
    path = [0] * (size + 1)
    while stack:
        i = stack.pop()
        run = runs[i]
        depth = run[1] - i
        path[depth] = i
        q = waiting[i]
        while q != -1:
            j = path[depth - queries[q][1]]
            previous = answers[q]
            answers[q] = (nodes[j], sums[j] - sums[i] + run[2] - runs[j][2])
            q = previous
        child = first[i]
        while child != -1:
            stack.append(child)
            child = sibling[child]


def solve(nxt, cost, queries):
    if not queries:
        return ()
    n = len(nxt)
    if n >= 128:
        result = _sparse(nxt, cost, queries)
        if result is not None:
            return result

    answers = [None] * len(queries)
    position = waiting = None
    nodes = []
    sums = [0]
    runs = []
    for q, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[q] = (start, 0)
            continue
        if steps == 1:
            answers[q] = (nxt[start], cost[start])
            continue
        if nxt[start] == start:
            answers[q] = (start, steps * cost[start])
            continue
        if steps <= 6:
            x, total = start, 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            answers[q] = (x, total)
            continue

        if position is None:
            position = [-1] * n
        i = position[start]
        if i == -1:
            i = len(nodes)
            end = i
            x = start
            total = sums[-1]
            while position[x] == -1:
                position[x] = end
                nodes.append(x)
                total += cost[x]
                sums.append(total)
                end += 1
                x = nxt[x]
            join = position[x]
            if join >= i:
                # A new cycle occupies the suffix [join, end).
                zero = base = join
                bias = rotation = 0
                period = end - join
                lap = total - sums[join]
            else:
                # A run has depth zero-i at i before reaching its cycle.
                # Its adjusted prefix sums[i]-bias joins the older prefix
                # continuously, even if the new run enters mid-cycle.
                _, zero, bias, base, period, lap, rotation = runs[join]
                bias += total - sums[join]
                if join >= zero:
                    zero = end
                    rotation = join - base
                else:
                    zero += end - join
            run = end, zero, bias, base, period, lap, rotation
            runs.extend([run] * (end - i))
        else:
            run = runs[i]

        target = i + steps
        if target < run[0]:
            answers[q] = (nodes[target], sums[target] - sums[i])
            continue

        end, zero, bias, base, period, lap, rotation = run
        if target >= zero:
            turns, offset = divmod(target - zero + rotation, period)
            j = base + offset
            answers[q] = (nodes[j], sums[j] - sums[i] + bias + turns * lap)
            continue

        # One merge is common. Only a second merge needs the tree pass.
        parent = runs[position[nxt[nodes[end - 1]]]]
        j = parent[1] - (zero - target)
        if j < parent[0]:
            answers[q] = (nodes[j], sums[j] - sums[i] + bias - parent[2])
        else:
            if waiting is None:
                waiting = [-1] * n
            # Answer slots temporarily link queries with the same start.
            answers[q] = waiting[i]
            waiting[i] = q

    if waiting is not None:
        _ancestors(nxt, queries, answers, waiting, position, nodes, sums, runs)
    return tuple(answers)

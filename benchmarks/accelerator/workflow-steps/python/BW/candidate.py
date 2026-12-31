"""Exact weighted walks in a functional graph, with call-local path sharing."""


def _solo(nxt, cost, x, steps):
    # Double the length of successive blocks until the anchor is on a
    # cycle and a full circuit fits inside a block, or the walk finishes.
    total = 0
    width = 1
    while steps:
        anchor = x
        block = 0
        take = min(width, steps)
        for length in range(1, take + 1):
            block += cost[x]
            x = nxt[x]
            if x == anchor:
                turns, tail = divmod(steps, length)
                total += turns * block
                for _ in range(tail):
                    total += cost[x]
                    x = nxt[x]
                return x, total
        total += block
        steps -= take
        width *= 2
    return x, total


def _finish_tails(waiting, nodes, prefix, owner, answers):
    # An unresolved endpoint lies above a merge, before the first path
    # of its component. Link only the union of the relevant suffixes.
    size = len(nodes)
    head = [-1] * size
    sibling = [-2] * size
    stack = []
    for start in waiting:
        pos = start
        while sibling[pos] == -2:
            segment = owner[pos]
            parent = pos + 1 if pos + 1 < segment[0] else segment[1]
            if owner[parent][2] == 0:
                # A zero shift identifies the component's first path.
                sibling[pos] = -1
                stack.append(pos)
                break
            sibling[pos] = head[parent]
            head[parent] = pos
            pos = parent

    # Depth counts steps until entry into the first path. In depth-first
    # order the active ancestors remain in their slots across siblings.
    active = [0] * (size + 1)
    while stack:
        pos = stack.pop()
        segment = owner[pos]
        depth = segment[4] - pos - segment[2]
        active[depth] = pos
        index = waiting.get(pos, -1)
        while index >= 0:
            previous, level, origin = answers[index]
            dest = active[level]
            total = prefix[dest] + owner[dest][3] - origin
            answers[index] = (nodes[dest], total)
            index = previous
        child = head[pos]
        while child >= 0:
            stack.append(child)
            child = sibling[child]


def solve(nxt, cost, queries):
    """Return (next state, accumulated cost) for each independent walk."""
    count = len(queries)
    if not count:
        return ()
    n = len(nxt)
    if n == 1:
        unit = cost[0]
        return tuple((0, steps * unit) for _, steps in queries)

    # The per-request allowance adds at most two graph lengths of work.
    # Reserve another eighth for isolated jobs among many trivial ones.
    allowance = 2 * n // count
    short = min(64, 9 + allowance)
    reserve = n // 8
    answers = [None] * count
    positions = None
    waiting = {}

    for index, query in enumerate(queries):
        start, steps = query
        if not steps:
            answers[index] = query
            continue
        first = nxt[start]
        if steps == 1:
            answers[index] = (first, cost[start])
            continue
        if first == start:
            answers[index] = (start, steps * cost[start])
            continue
        second = nxt[first]
        if steps == 2:
            answers[index] = (second, cost[start] + cost[first])
            continue
        if second == start:
            turns, tail = divmod(steps, 2)
            total = turns * (cost[start] + cost[first])
            answers[index] = (first, total + cost[start]) if tail else (start, total)
            continue
        if steps <= short:
            x = second
            total = cost[start] + cost[first]
            for _ in range(steps - 2):
                total += cost[x]
                x = nxt[x]
            answers[index] = (x, total)
            continue
        if positions is None:
            if steps <= allowance or steps <= reserve or count - index <= 2:
                if steps > allowance:
                    reserve -= steps
                answers[index] = _solo(nxt, cost, start, steps)
                continue
            # Sparse batches may touch only a few short components.
            if n > 2048 and 128 * count < n:
                positions = {}
                locate = positions.get
            else:
                positions = [None] * n
                locate = None
            nodes = []
            prefix = [0]
            owner = []

        pos = positions[start] if locate is None else locate(start)
        if pos is None:
            if steps <= allowance:
                answers[index] = _solo(nxt, cost, start, steps)
                continue
            # Concatenate newly discovered paths, each ending on its
            # first previously seen state. A segment record is shared
            # by all of its positions, including any cycle it contains.
            pos = end = len(nodes)
            x = start
            join = None
            running = prefix[-1]
            while join is None:
                positions[x] = end
                nodes.append(x)
                running += cost[x]
                prefix.append(running)
                end += 1
                x = nxt[x]
                join = positions[x] if locate is None else locate(x)

            # Position + shift and prefix + bias agree on both sides
            # of a splice. The first segment contains the unique cycle.
            if join >= pos:
                segment = (end, join, 0, 0, pos, join, end - join, running - prefix[join])
            else:
                _, _, shift, bias, entry, cycle, period, lap = owner[join]
                if shift == 0:
                    entry = join
                shift += join - end
                bias += prefix[join] - running
                segment = (end, join, shift, bias, entry, cycle, period, lap)
            if end == pos + 1:
                owner.append(segment)
            else:
                owner.extend([segment] * (end - pos))
        else:
            segment = owner[pos]

        target = pos + steps
        if target < segment[0]:
            answers[index] = (nodes[target], prefix[target] - prefix[pos])
            continue

        end, join, shift, bias, entry, cycle, period, lap = segment
        coordinate = target + shift
        origin = prefix[pos] + bias
        if coordinate >= entry:
            if coordinate >= cycle + period:
                turns, offset = divmod(coordinate - cycle, period)
                dest = cycle + offset
                total = turns * lap + prefix[dest] - origin
                answers[index] = (nodes[dest], total)
            else:
                answers[index] = (nodes[coordinate], prefix[coordinate] - origin)
            continue

        # Many tail walks cross just one splice. If the parent segment
        # is too short, record a depth lookup for the offline traversal.
        parent = owner[join]
        dest = coordinate - parent[2]
        if dest < parent[0]:
            answers[index] = (nodes[dest], prefix[dest] + parent[3] - origin)
        else:
            answers[index] = (waiting.get(join, -1), entry - coordinate, origin)
            waiting[join] = index

    if waiting:
        _finish_tails(waiting, nodes, prefix, owner, answers)
    return tuple(answers)

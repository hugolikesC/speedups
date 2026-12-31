"""Weighted successor walks using shared paths and one jump per path."""


class _Path:
    __slots__ = ("parent", "jump", "level", "beyond", "wrap", "bias", "cycle")


def _bounded(nxt, cost, node, steps):
    """Walk without an index, testing for a cycle over doubling intervals."""
    total = 0
    width = 1
    while steps:
        origin = node
        saved = total
        block = min(width, steps)
        for length in range(1, block + 1):
            total += cost[node]
            node = nxt[node]
            if node == origin:
                laps, tail = divmod(steps, length)
                total = saved + laps * (total - saved)
                for _ in range(tail):
                    total += cost[node]
                    node = nxt[node]
                return node, total
        steps -= block
        width += width
    return node, total


def solve(nxt, cost, queries):
    if not queries:
        return ()
    if len(queries) == 1:
        start, steps = queries[0]
        return (_bounded(nxt, cost, start, steps),)

    # Give each request an equal share of n steps. A small common reserve
    # covers occasional longer walks among many zero or trivial requests.
    cutoff = len(nxt) // len(queries)
    reserve = len(nxt) // 16
    find = None
    nodes = []
    prefix = []
    owners = []
    answers = []
    append = answers.append
    for start, steps in queries:
        if steps == 0:
            append((start, 0))
            continue
        if steps == 1:
            append((nxt[start], cost[start]))
            continue
        if nxt[start] == start:
            append((start, steps * cost[start]))
            continue
        if steps <= 5:
            node = start
            total = 0
            for _ in range(steps):
                total += cost[node]
                node = nxt[node]
            append((node, total))
            continue

        idx = None if find is None else find(start)
        if idx is None:
            if steps <= cutoff + reserve:
                if steps > cutoff:
                    reserve -= steps - cutoff
                append(_bounded(nxt, cost, start, steps))
                continue
            if find is None:
                # A few requests on a huge graph may touch only a tiny orbit.
                if cutoff >= 128:
                    position = {}
                    find = position.get
                else:
                    position = [None] * len(nxt)
                    find = position.__getitem__

            path = _Path()
            idx = len(nodes)
            node = start
            subtotal = 0
            join = None
            while join is None:
                position[node] = len(nodes)
                nodes.append(node)
                prefix.append(subtotal)
                owners.append(path)
                subtotal += cost[node]
                node = nxt[node]
                join = find(node)

            end = len(nodes)
            if join >= idx:
                # The edge after the last new node wraps to the cycle start.
                # Use the prefix at that start as the common cost origin.
                gain = subtotal - prefix[join]
                path.cycle = (join, end - join, gain)
                path.wrap = end
                path.beyond = path.level = 0
                path.bias = gain
                path.parent = path.jump = None
            else:
                parent = owners[join]
                path.parent = parent
                path.cycle = parent.cycle
                path.beyond = parent.wrap - join
                path.wrap = end + path.beyond
                path.bias = subtotal + parent.bias - prefix[join]

                # Two consecutive equal jumps plus one link make a jump
                # of length 2**k - 1. All links go to strictly older paths.
                path.level = parent.level + 1
                hop = parent.jump
                if (hop is not None and hop.jump is not None
                        and parent.level - hop.level == hop.level - hop.jump.level):
                    path.jump = hop.jump
                else:
                    path.jump = parent
        else:
            path = owners[idx]

        # At index i, wrap - i counts steps to the shared wrapping edge.
        # bias - prefix[i] measures their cost less the common cost origin.
        remaining = path.wrap - idx - steps
        if remaining <= 0:
            base, period, gain = path.cycle
            laps, offset = divmod(-remaining, period)
            dest = base + offset
            total = path.bias - prefix[idx] + laps * gain + prefix[dest]
        elif remaining > path.beyond:
            dest = idx + steps
            total = prefix[dest] - prefix[idx]
        else:
            # Find the containing path, then subtract its remaining cost.
            initial = path.bias - prefix[idx]
            while remaining <= path.beyond:
                jump = path.jump
                path = jump if remaining <= jump.beyond else path.parent
            dest = path.wrap - remaining
            total = initial - path.bias + prefix[dest]
        append((nodes[dest], total))
    return tuple(answers)

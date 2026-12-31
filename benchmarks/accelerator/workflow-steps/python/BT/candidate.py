"""Exact destination and signed cost for a batch of functional graph walks."""


def _single(nxt, cost, x, steps):
    """Use doubling checkpoints to recognize a cycle in constant space."""
    width = 1
    total = 0
    while steps:
        anchor = x
        before = total
        block = min(width, steps)
        for distance in range(1, block + 1):
            total += cost[x]
            x = nxt[x]
            if x == anchor:
                turns, rest = divmod(steps - distance, distance)
                total += turns * (total - before)
                for _ in range(rest):
                    total += cost[x]
                    x = nxt[x]
                return x, total
        steps -= block
        width *= 2
    return x, total


class _Run:
    """One contiguous stretch of new states in discovery order."""

    __slots__ = ("end", "cut", "origin", "bias", "ring", "parent", "jump", "span", "limit")

    def __init__(self, start, end, link, owners, prefix):
        self.end = end
        if link >= start:
            # This run ends by returning to its own cycle entry.
            self.cut = self.span = 0
            self.origin = end
            self.bias = prefix[end] - prefix[link]
            self.ring = link, end - link, self.bias
            return

        # Each component has one fixed cycle entry. At layout index i
        # the designated visit is origin-i steps away. Its cost is
        # bias-prefix[i]+prefix[entry], including a full turn at entry.
        parent = owners[link]
        self.ring = parent.ring
        self.cut = parent.origin - link
        self.origin = end + self.cut
        self.bias = prefix[end] - prefix[link] + parent.bias
        self.parent = link

        # A shortcut crosses a block of 2**j-1 whole run boundaries.
        # Combine two equal consecutive blocks with the new boundary.
        if parent.span:
            middle = owners[parent.jump]
            if parent.span == middle.span:
                self.jump = middle.jump
                self.span = 2 * parent.span + 1
                self.limit = middle.limit
                return
        self.jump = link
        self.span = 1
        self.limit = self.cut


def solve(nxt, cost, queries):
    if not queries:
        return ()
    answers = []
    emit = answers.append
    sparse = len(nxt) // len(queries)
    where = None
    for query in queries:
        x, steps = query
        if not steps:
            emit(query)
            continue
        y = nxt[x]
        if steps == 1:
            emit((y, cost[x]))
            continue
        if y == x:
            emit((x, steps * cost[x]))
            continue
        if steps <= 12:
            total = cost[x]
            for _ in range(steps - 1):
                total += cost[y]
                y = nxt[y]
            emit((y, total))
            continue

        i = -1 if where is None else where[x]
        if i < 0:
            z = nxt[y]
            if z == y:
                emit((y, cost[x] + (steps - 1) * cost[y]))
                continue
            if z == x:
                turns, odd = divmod(steps, 2)
                emit((y if odd else x, turns * (cost[x] + cost[y]) + odd * cost[x]))
                continue
            if where is None:
                # Before indexing, the sum of all sparse limits is at most n.
                if len(queries) == 1 or steps <= sparse:
                    emit(_single(nxt, cost, x, steps))
                    continue
                where = [-1] * len(nxt)
                nodes = []
                prefix = [0]
                owners = []

            i = where[y]
            if i >= 0:
                # Pay a single joining edge without allocating a one-state run.
                steps -= 1
                run = owners[i]
                baseline = prefix[i] - cost[x]
            else:
                i = len(nodes)
                baseline = running = prefix[-1]
                while where[x] < 0:
                    where[x] = len(nodes)
                    nodes.append(x)
                    running += cost[x]
                    prefix.append(running)
                    x = nxt[x]
                end = len(nodes)
                run = _Run(i, end, where[x], owners, prefix)
                owners.extend([run] * (end - i))
        else:
            run = owners[i]
            baseline = prefix[i]

        stop = i + steps
        if stop < run.end:
            emit((nodes[stop], prefix[stop] - baseline))
            continue

        depth = run.origin - stop
        offset = run.bias - baseline
        if depth <= 0:
            entry, period, weight = run.ring
            turns, phase = divmod(-depth, period)
            j = entry + phase
            emit((nodes[j], offset + turns * weight + prefix[j]))
        else:
            # The endpoint is before the designated visit to the ring.
            # A block is safe to skip only through its final attachment.
            while depth <= run.cut:
                run = owners[run.jump if depth <= run.limit else run.parent]
            j = run.origin - depth
            emit((nodes[j], offset + prefix[j] - run.bias))
    return tuple(answers)

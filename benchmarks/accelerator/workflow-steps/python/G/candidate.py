"""Exact weighted walks in a functional graph, using only forward edges."""


def _walk(nxt, cost, state, steps):
    """Use doubling blocks to find a return with constant auxiliary space."""
    total = 0
    block = 1
    while steps:
        anchor, previous = state, total
        size = min(block, steps)
        for length in range(1, size + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                laps, tail = divmod(steps - length, length)
                total += laps * (total - previous)
                for _ in range(tail):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= size
        block *= 2
    return state, total


class _Run:
    """A forward segment of newly discovered states ending at a known state."""

    __slots__ = ("exit_depth", "origin", "total", "cycle", "parent", "jump", "span")

    def __init__(self, first, end, join, subtotal, before, owners):
        # The common reference point is just after the first closing edge
        # of a component. A state at position i takes origin-i steps to it
        # and pays total-before[i]. The reference can include a full lap.
        if join >= first:
            self.exit_depth = 0
            self.origin = end
            self.total = subtotal
            self.cycle = join, end - join, subtotal - before[join], before[join]
            self.parent = self.jump = None
            self.span = 0
        else:
            parent = owners[join]
            self.parent = parent
            self.exit_depth = parent.origin - join
            self.origin = end + self.exit_depth
            self.total = subtotal + parent.total - before[join]
            self.cycle = parent.cycle

            # Join two equal shortcut lengths and this new edge into one
            # larger shortcut. Otherwise store just the edge to the parent.
            if parent.span and parent.span == parent.jump.span:
                self.jump = parent.jump.jump
                self.span = 2 * parent.span + 1
            else:
                self.jump = parent
                self.span = 1


def solve(nxt, cost, queries):
    """Return (state, signed cost) for every request, in its original order."""
    count = len(queries)
    if count == 0:
        return ()
    if count == 1:
        start, steps = queries[0]
        return (_walk(nxt, cost, start, steps),)

    n = len(nxt)
    # Bound the total work spent on moderate requests outside the index.
    budget = n // 4
    sparse = 64 * count < n
    positions = None
    states, before, owners = [], [], []
    answers = []
    append = answers.append

    for start, steps in queries:
        if steps == 0:
            append((start, 0))
            continue
        second = nxt[start]
        if steps == 1:
            append((second, cost[start]))
            continue
        if second == start:
            append((start, steps * cost[start]))
            continue
        if steps <= 8:
            x = nxt[second]
            amount = cost[start] + cost[second]
            for _ in range(steps - 2):
                amount += cost[x]
                x = nxt[x]
            append((x, amount))
            continue
        if nxt[second] == start:
            pairs, odd = divmod(steps, 2)
            amount = pairs * (cost[start] + cost[second])
            append((second, amount + cost[start]) if odd else (start, amount))
            continue
        if positions is None:
            pos = None
        else:
            pos = positions.get(start) if sparse else positions[start]
        if pos is None:
            # Even after indexing one component, a modest new request
            # need not index an unrelated tail that lies beyond its stop.
            if steps <= budget:
                budget -= steps
                append(_walk(nxt, cost, start, steps))
                continue
            if positions is None:
                positions = {} if sparse else [None] * n
            # Only new states are appended. Each run has its own zero
            # prefix, and a join borrows the already indexed suffix.
            first = len(states)
            x, subtotal = start, 0
            while pos is None:
                positions[x] = len(states)
                states.append(x)
                before.append(subtotal)
                subtotal += cost[x]
                x = nxt[x]
                pos = positions.get(x) if sparse else positions[x]
            end = len(states)
            run = _Run(first, end, pos, subtotal, before, owners)
            if end == first + 1:
                owners.append(run)
            else:
                owners.extend([run] * (end - first))
            pos = first
        else:
            run = owners[pos]

        # Remaining distance to the component reference after the query.
        depth = run.origin - pos - steps
        if depth > run.exit_depth:
            dest = pos + steps
            amount = before[dest] - before[pos]
        elif depth <= 0:
            begin, period, lap_cost, base = run.cycle
            laps, extra = divmod(-depth, period)
            dest = begin + extra
            amount = run.total - before[pos] + laps * lap_cost + before[dest] - base
        else:
            # The endpoint precedes the cycle reference but falls outside
            # the current run. Exit depths strictly decrease toward the root.
            # Shortcut spans increase, except for a possible initial tie.
            # If a shortcut overshoots, one parent edge exposes its two
            # smaller halves. At most one can still be taken in full.
            amount = run.total - before[pos]
            run = run.parent
            while depth <= run.exit_depth:
                jump = run.jump
                run = jump if depth <= jump.exit_depth else run.parent
            dest = run.origin - depth
            amount -= run.total - before[dest]
        append((states[dest], amount))

    return tuple(answers)

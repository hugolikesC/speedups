"""Answer weighted walks on a deterministic graph without retaining an index.

The selected implementation comes from the workflow-steps comparison. Only
information local to this call can be reused. Costs can have either sign.
"""

__all__ = ("walk",)


def _validate(nxt, cost, queries):
    if type(nxt) is not tuple or not 1 <= len(nxt) <= 200000:
        raise ValueError("expected a tuple of 1 through 200000 successors")
    n = len(nxt)
    if type(cost) is not tuple or len(cost) != n:
        raise ValueError("expected one cost per state in a tuple")
    if type(queries) is not tuple or len(queries) > 200000:
        raise ValueError("expected a tuple of up to 200000 questions")
    for state in nxt:
        if type(state) is not int or not 0 <= state < n:
            raise ValueError("successor must be a plain integer state index")
    for value in cost:
        if type(value) is not int or not -1000000 <= value <= 1000000:
            raise ValueError("cost must be a plain integer of magnitude at most 1000000")
    for item in queries:
        if type(item) is not tuple or len(item) != 2:
            raise ValueError("each question must be a (state, steps) pair")
        state, steps = item
        if type(state) is not int or not 0 <= state < n:
            raise ValueError("start must be a plain integer state index")
        if type(steps) is not int or not 0 <= steps <= 10**15:
            raise ValueError("expected a plain integer step count from 0 to 10**15")


def walk(nxt, cost, queries):
    """Return (destination, total departure cost) for each (start, steps)."""
    _validate(nxt, cost, queries)
    return _solve(nxt, cost, queries)


def _reference(nxt, cost, queries):
    """Answer independently by squaring the transition and summing its costs."""
    places = [x for x, _ in queries]
    totals = [0] * len(queries)
    steps = [t for _, t in queries]
    power = 1
    maximum = max(steps, default=0)
    while power <= maximum:
        for i, t in enumerate(steps):
            if power & t:
                x = places[i]
                totals[i] += cost[x]
                places[i] = nxt[x]
        power *= 2
        if power <= maximum:
            cost = [a + cost[j] for a, j in zip(cost, nxt)]
            nxt = [nxt[j] for j in nxt]
    return tuple(zip(places, totals))


def _probe(nxt, cost, state, steps):
    """Use doubling windows to detect a cycle without allocating an index."""
    total = 0
    if steps <= 8:
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        return state, total
    width = 1
    while steps:
        anchor = state
        before = total
        take = min(width, steps)
        for span in range(1, take + 1):
            total += cost[state]
            state = nxt[state]
            if state == anchor:
                turns, tail = divmod(steps - span, span)
                total += turns * (total - before)
                for _ in range(tail):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= take
        width *= 2
    return state, total


class _Path:
    """One contiguous run of newly indexed states and its continuation."""

    __slots__ = (
        "end", "gate", "phase", "bias", "ring",
        "parent", "jump", "span", "cut",
    )

    def __init__(self, begin, end, link, paths, prefix):
        self.end = end
        self.span = 0
        if link >= begin:
            # The suffix from link through end-1 is a complete cycle.
            self.ring = (link, end - link, prefix[end] - prefix[link])
            self.gate = link
            self.phase = 0
            self.bias = 0
            return

        older = paths[link]
        self.ring = older.ring
        # prefix[i] - bias increases by the outgoing edge cost, even where
        # the path continues at an earlier index. A cycle wrap is separate.
        self.bias = prefix[end] - prefix[link] + older.bias
        remaining = older.gate - link
        if remaining <= 0:
            # The link enters a cycle directly, possibly in its middle.
            self.gate = end
            self.phase = older.phase - remaining
            return

        self.gate = end + remaining
        self.phase = older.phase
        self.parent = older
        # A skew binary list of jumps. Merge two equal spans plus this
        # edge, or prepend a single edge. cut is the remaining distance
        # to the cycle at the landing point, measured in actual steps.
        # Spans have sizes 2**j-1 and increase along the jump chain except
        # for a possible equal leading pair. Opening an oversized jump
        # exposes its two half-sized jumps after the first parent edge.
        if older.span and older.span == older.jump.span:
            second = older.jump
            self.jump = second.jump
            self.cut = second.cut
            self.span = 2 * older.span + 1
        else:
            self.jump = older
            self.cut = remaining
            self.span = 1


def _solve(nxt, cost, queries):
    """Return each walk's endpoint and sum of source-state costs, in order."""
    if not queries:
        return ()
    if len(queries) == 1:
        state, steps = queries[0]
        return (_probe(nxt, cost, state, steps),)

    n = len(nxt)
    # Unindexed probes together use at most n steps. Very short walks
    # always cost a bounded number of additions per request.
    allowance = n // len(queries)
    sparse = allowance > 32
    where = None
    order = []
    prefix = [0]
    paths = []
    answers = []
    emit = answers.append
    for state, steps in queries:
        if not steps:
            emit((state, 0))
            continue
        if nxt[state] == state:
            emit((state, steps * cost[state]))
            continue
        if steps <= 8:
            total = 0
            for _ in range(steps):
                total += cost[state]
                state = nxt[state]
            emit((state, total))
            continue
        index = None
        if where is not None:
            index = where.get(state) if sparse else where[state]
        if index is None:
            if steps <= allowance:
                emit(_probe(nxt, cost, state, steps))
                continue
            if where is None:
                where = {} if sparse else [None] * n
            index = len(order)
            total = prefix[-1]
            link = None
            while link is None:
                where[state] = len(order)
                order.append(state)
                total += cost[state]
                prefix.append(total)
                state = nxt[state]
                link = where.get(state) if sparse else where[state]
            end = len(order)
            path = _Path(index, end, link, paths, prefix)
            paths.extend([path] * (end - index))
        else:
            path = paths[index]

        goal = index + steps
        if goal < path.end:
            emit((order[goal], prefix[goal] - prefix[index]))
            continue
        offset = path.bias - prefix[index]
        if goal >= path.gate:
            base, period, gain = path.ring
            turns, phase = divmod(goal - path.gate + path.phase, period)
            dest = base + phase
            emit((order[dest], prefix[dest] + offset + turns * gain))
            continue

        # The walk ends on a different path, still before the cycle.
        # Remaining distance to the cycle uniquely identifies the target
        # on this ancestry chain. Never jump past the target depth.
        depth = path.gate - goal
        while goal >= path.end:
            path = path.jump if depth <= path.cut else path.parent
            goal = path.gate - depth
        emit((order[goal], prefix[goal] + offset - path.bias))
    return tuple(answers)

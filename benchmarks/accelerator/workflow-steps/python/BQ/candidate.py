"""Weighted functional walks with lazy path discovery."""


class _Path:
    __slots__ = ("begin", "end", "link", "entry", "shift", "bias",
                 "cycle", "period", "gain")


def _solo(nxt, cost, point, steps):
    """Use doubling checkpoints when building a graph index is unnecessary."""
    total = 0
    window = 1
    while True:
        anchor, before = point, total
        for taken in range(1, min(steps, window) + 1):
            total += cost[point]
            point = nxt[point]
            if point == anchor:
                laps, rest = divmod(steps - taken, taken)
                total += laps * (total - before)
                for _ in range(rest):
                    total += cost[point]
                    point = nxt[point]
                return point, total
        if steps <= window:
            return point, total
        steps -= window
        window *= 2


def _discover(nxt, cost, point, where, states, sums, owner):
    """Append a new path until it closes a cycle or joins an earlier path."""
    path = _Path()
    path.begin = len(states)
    total = sums[-1]
    while where[point] < 0:
        where[point] = len(states)
        states.append(point)
        total += cost[point]
        sums.append(total)
        point = nxt[point]
    end = path.end = len(states)
    link = path.link = where[point]
    if link >= path.begin:
        path.entry = path.cycle = link
        path.period = end - link
        path.gain = sums[end] - sums[link]
        path.shift = -link
        path.bias = 0
    else:
        parent = owner[link]
        path.cycle = parent.cycle
        path.period = parent.period
        path.gain = parent.gain
        # At a join, index end becomes index link. Translate both the
        # cycle clock and the cumulative cost across this discontinuity.
        path.entry = end + max(0, parent.entry - link)
        path.shift = parent.shift + link - end
        path.bias = parent.bias + sums[end] - sums[link]
    owner.extend([path] * (end - path.begin))


def _finish(states, sums, owner, waiting, queries, answers):
    """Walk only the tail forest backwards for the unresolved ancestors."""
    forks = [None] * len(states)
    todo = []
    begin = 0
    while begin < len(owner):
        path = owner[begin]
        if path.entry > path.end:
            # Forward lookups have finished. Reuse the link field to
            # chain together the branches at this attachment point.
            parent = path.link
            path.link = forks[parent]
            forks[parent] = path.end - 1
        elif path.entry > begin:
            # The last tail state is one step away from its cycle.
            todo.append(path.entry - 1)
        begin = path.end

    spine = [0] * (len(states) + 1)
    while todo:
        pos = todo.pop()
        path = owner[pos]
        while pos >= path.begin:
            depth = path.entry - pos
            spine[depth] = pos
            i = waiting[pos]
            if i is not None:
                origin = path.bias - sums[pos]
                while i is not None:
                    target = spine[depth - queries[i][1]]
                    previous = answers[i]
                    answers[i] = (states[target], sums[target] - owner[target].bias + origin)
                    i = previous
            child = forks[pos]
            if child is not None:
                if pos > path.begin:
                    todo.append(pos - 1)
                while child is not None:
                    todo.append(child)
                    child = owner[child].link
                break
            pos -= 1


def solve(nxt, cost, queries):
    if not queries:
        return ()
    count = len(queries)
    # Across all such sparse queries, the step budget is at most n/4.
    sparse = len(nxt) // (4 * count)
    answers = [None] * count
    where = waiting = None
    states, sums, owner = [], [0], []
    extra_hops = count
    for i, (point, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = (point, 0)
            continue
        if steps == 1:
            answers[i] = (nxt[point], cost[point])
            continue
        if nxt[point] == point:
            answers[i] = (point, steps * cost[point])
            continue
        if steps <= 8:
            total = 0
            for _ in range(steps):
                total += cost[point]
                point = nxt[point]
            answers[i] = (point, total)
            continue
        if count == 1 or (steps <= sparse and (where is None or where[point] < 0)):
            answers[i] = _solo(nxt, cost, point, steps)
            continue

        if where is None:
            where = [-1] * len(nxt)
        if where[point] < 0:
            _discover(nxt, cost, point, where, states, sums, owner)
        pos = where[point]
        path = owner[pos]
        target = pos + steps
        if target < path.end:
            answers[i] = (states[target], sums[target] - sums[pos])
        elif target >= path.entry:
            laps, offset = divmod(target + path.shift, path.period)
            dest = path.cycle + offset
            answers[i] = (states[dest], laps * path.gain + sums[dest] - sums[pos] + path.bias)
        else:
            # Try the first join and a shared budget of further joins.
            # This avoids a forest traversal for occasional crossings.
            parent = owner[path.link]
            dest = path.link + target - path.end
            while dest >= parent.end and extra_hops:
                extra_hops -= 1
                dest = parent.link + dest - parent.end
                parent = owner[parent.link]
            if dest < parent.end:
                answers[i] = (states[dest], sums[dest] - sums[pos] + path.bias - parent.bias)
            else:
                if waiting is None:
                    waiting = [None] * len(nxt)
                # Vacant result slots link queries starting at the same position.
                answers[i] = waiting[pos]
                waiting[pos] = i
    if waiting is not None:
        del where
        _finish(states, sums, owner, waiting, queries, answers)
    return tuple(answers)

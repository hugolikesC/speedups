"""Exact sums on functional graphs using shared paths and rotated cycles."""


def _single(nxt, cost, x, steps):
    """Walk a sparse request without allocating a graph index."""
    anchor = x
    saved = start = total = 0
    checkpoint = 1
    for done in range(1, steps + 1):
        total += cost[x]
        x = nxt[x]
        if x == anchor:
            # The cost difference is exactly one trip back to anchor.
            turns, left = divmod(steps - done, done - start)
            total += turns * (total - saved)
            for _ in range(left):
                total += cost[x]
                x = nxt[x]
            break
        if done == checkpoint:
            # Eventually a whole lap fits between successive checkpoints.
            anchor, start, saved = x, done, total
            checkpoint += checkpoint
    return x, total


def _finish_tails(nxt, queries, where, order, prefix, runs, pending, answers):
    """Resolve endpoints lying beyond several joins, but before a cycle."""
    size = len(order)
    child = [-1] * size
    sibling = [-1] * size
    todo = []

    # Reverse only the edges between runs. A run reaching a cycle
    # directly starts a separate tree at distance one from that cycle.
    first = 0
    while first < size:
        stop, gate, _, _, _ = runs[first]
        if gate > stop:
            parent = where[nxt[order[stop - 1]]]
            sibling[first] = child[parent]
            child[parent] = first
        elif first < gate:
            todo.append(first)
        first = stop

    # Scan outward. Children attached deepest were pushed last, so a
    # completed branch only overwrites depths no later sibling needs.
    ancestor = [0] * (size + 1)
    while todo:
        first = todo.pop()
        stop, gate, _, bias, _ = runs[first]
        for p in range(min(stop, gate) - 1, first - 1, -1):
            depth = gate - p
            ancestor[depth] = p
            request = pending[p]
            while request >= 0:
                end = ancestor[depth - queries[request][1]]
                total = prefix[end] - prefix[p] + bias - runs[end][3]
                previous = answers[request]
                answers[request] = (order[end], total)
                request = previous
            branch = child[p]
            while branch >= 0:
                todo.append(branch)
                branch = sibling[branch]


def solve(nxt, cost, queries):
    """Return ordered (state, cost) pairs, charging each departure."""
    if not queries:
        return ()
    if len(queries) == 1:
        return (_single(nxt, cost, *queries[0]),)
    n = len(nxt)
    # Collectively the unindexed walks below cost at most n + 5*m steps.
    allowance = n // len(queries)
    short = min(64, 5 + allowance)
    where = None
    order = []
    prefix = [0]
    runs = []
    pending = None
    answers = []
    emit = answers.append

    for start, steps in queries:
        if steps == 0:
            emit((start, 0))
            continue
        if steps == 1:
            emit((nxt[start], cost[start]))
            continue
        if nxt[start] == start:
            emit((start, steps * cost[start]))
            continue
        if steps <= short:
            x = start
            total = 0
            for _ in range(steps):
                total += cost[x]
                x = nxt[x]
            emit((x, total))
            continue
        if steps <= allowance and (where is None or where[start] < 0):
            emit(_single(nxt, cost, start, steps))
            continue

        if where is None:
            where = [-1] * n
        p = where[start]
        if p < 0:
            # Append one contiguous run of previously unseen states.
            p = len(order)
            x = start
            total = prefix[-1]
            while where[x] < 0:
                where[x] = len(order)
                order.append(x)
                total += cost[x]
                prefix.append(total)
                x = nxt[x]
            stop = len(order)
            join = where[x]
            if join >= p:
                # The suffix beginning at join is a complete cycle.
                cycle = (join, stop - join, total - prefix[join])
                gate = origin = join
                bias = 0
            else:
                # Project the earlier run into this run's coordinates.
                # gate is the first cyclic position. origin represents
                # phase zero and can precede gate for a rotated entry.
                _, parent_gate, parent_origin, parent_bias, cycle = runs[join]
                gate = stop + max(0, parent_gate - join)
                origin = stop - join + parent_origin
                # prefix[p] - bias increases by cost[order[p]] along
                # each tail edge, including this noncontiguous join.
                bias = total - prefix[join] + parent_bias
            run = (stop, gate, origin, bias, cycle)
            runs.extend([run] * (stop - p))
        else:
            stop, gate, origin, bias, cycle = runs[p]

        target = p + steps
        if target < stop:
            emit((order[target], prefix[target] - prefix[p]))
        elif target >= gate:
            base, period, lap = cycle
            turns, offset = divmod(target - origin, period)
            end = base + offset
            emit((order[end], prefix[end] - prefix[p] + bias + turns * lap))
        else:
            # An endpoint in the next run needs just one extra subtraction.
            join = where[nxt[order[stop - 1]]]
            end = join + target - stop
            if end < runs[join][0]:
                total = prefix[stop] - prefix[p] + prefix[end] - prefix[join]
                emit((order[end], total))
            else:
                # Use unfilled answer slots as links between requests.
                if pending is None:
                    pending = [-1] * n
                previous = pending[p]
                pending[p] = len(answers)
                emit(previous)

    if pending is not None:
        _finish_tails(nxt, queries, where, order, prefix, runs, pending, answers)
    return tuple(answers)

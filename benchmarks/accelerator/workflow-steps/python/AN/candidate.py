"""Exact batched costs and destinations in a functional graph."""

from itertools import accumulate


def _single(nxt, cost, state, steps):
    """Probe doubling blocks until a checkpoint repeats or the walk ends."""
    total = 0
    width = 1
    while steps:
        checkpoint = state
        before = total
        length = min(width, steps)
        for used in range(1, length + 1):
            total += cost[state]
            state = nxt[state]
            if state == checkpoint:
                turns, tail = divmod(steps - used, used)
                total += turns * (total - before)
                for _ in range(tail):
                    total += cost[state]
                    state = nxt[state]
                return state, total
        steps -= length
        width *= 2
    return state, total


def solve(nxt, cost, queries):
    count = len(queries)
    if not count:
        return ()
    if count == 1:
        return (_single(nxt, cost, *queries[0]),)

    answers = [None] * count
    # Across all queries, these independent probes can cost at most n/4
    # steps. Tiny requests and very short cycles need no index at all.
    budget = len(nxt) // (4 * count)
    pending = None
    roots = []
    for i, (start, steps) in enumerate(queries):
        if steps == 0:
            answers[i] = queries[i]
            continue
        first = nxt[start]
        if first == start:
            answers[i] = (start, cost[start] * steps)
            continue
        if steps == 1:
            answers[i] = (first, cost[start])
            continue
        second = nxt[first]
        if steps == 2:
            answers[i] = (second, cost[start] + cost[first])
            continue
        if second == first:
            answers[i] = (first, cost[start] + (steps - 1) * cost[first])
            continue
        if second == start:
            turns, odd = divmod(steps, 2)
            total = turns * (cost[start] + cost[first])
            answers[i] = (first, total + cost[start]) if odd else (start, total)
            continue
        if steps <= 6:
            state = second
            total = cost[start] + cost[first]
            for _ in range(steps - 2):
                total += cost[state]
                state = nxt[state]
            answers[i] = (state, total)
            continue
        if steps <= budget:
            answers[i] = _single(nxt, cost, start, steps)
            continue

        if pending is None:
            pending = [None] * len(nxt)
        slot = pending[start]
        if slot is None:
            # Negative tags distinguish the current trail from all earlier
            # ones. A nonnegative integer holds one query without a list.
            tag = -1 - start
            trail = []
            x = start
            while pending[x] is None:
                pending[x] = tag
                trail.append(x)
                x = nxt[x]
            endpoint = pending[x]
            if endpoint == tag:
                roots.append((trail, x))
            elif type(endpoint) is int:
                pending[x] = [trail] if endpoint < 0 else [endpoint, trail]
            else:
                endpoint.append(trail)
            pending[start] = i
        elif type(slot) is int:
            pending[start] = i if slot < 0 else [slot, i]
        else:
            slot.append(i)

    if not roots:
        return tuple(answers)

    weight = cost.__getitem__
    for path, entry in roots:
        # Reverse the first orbit so one step decrements a stack index.
        # Index zero wraps to the last cycle index. A descending cursor
        # leaves the arrays intact until a branch uses the vacated space.
        path.reverse()
        period = path.index(entry) + 1
        sums = list(accumulate(map(weight, path)))
        cycle, prefix = path, sums
        turn_cost = sums[period - 1]
        depth = len(path) - 1
        while depth >= 0:
            events = pending[path[depth]]
            if type(events) is int:
                if events < 0:
                    depth -= 1
                    continue
                event = events
                last = True
            elif events:
                event = events.pop()
                if type(event) is list:
                    # Save the ring only if the branch would overwrite it.
                    keep = depth + 1
                    if keep < period and cycle is path:
                        cycle, prefix = path[:period], sums[:period]
                    del path[keep:]
                    del sums[keep:]
                    running = sums[depth]
                    for x in reversed(event):
                        running += cost[x]
                        path.append(x)
                        sums.append(running)
                    depth += len(event)
                    continue
                last = not events
            else:
                depth -= 1
                continue
            target = depth - queries[event][1]
            if target >= 0:
                answers[event] = (path[target], sums[depth] - sums[target])
            else:
                # A negative index crosses the cut. Python's floor
                # quotient is minus the number of wraps to pay for.
                turns, index = divmod(target, period)
                total = sums[depth] - prefix[index] - turns * turn_cost
                answers[event] = (cycle[index], total)
            if last:
                depth -= 1
    return tuple(answers)

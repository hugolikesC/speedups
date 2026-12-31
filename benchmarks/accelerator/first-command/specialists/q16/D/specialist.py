"""Elapsed seconds and destination for convention hall cleaning previews."""

from bisect import bisect_right


def _index_wing(nxt, cost, base, stop, phase, clock):
    """Assign signed positions and times relative to the supply closet."""
    cycle = []
    point = base
    elapsed = 0
    while True:
        phase[point] = len(cycle)
        clock[point] = elapsed
        cycle.append(point)
        elapsed += cost[point]
        point = nxt[point]
        if point == base:
            break

    # All rooms follow the floor IDs. Their successors are either the
    # closet or the next larger room, already indexed in reverse order.
    period = len(cycle)
    for room in range(stop - 1, base + period - 1, -1):
        after = nxt[room]
        phase[room] = phase[after] - 1
        clock[room] = clock[after] - cost[room]
    return cycle, period, elapsed


def solve(nxt, cost, queries):
    if not queries:
        return ()
    n = len(nxt)
    if n == 1:
        rate = cost[0]
        return tuple((0, steps * rate) for _, steps in queries)

    # Avoid constructing a directory for a whole batch of short previews.
    # The generator places the longest trip first. Check the rest as well
    # to support the same trips in any order.
    if queries[0][1] <= 8 and all(steps <= 8 for _, steps in queries):
        answers = []
        for point, steps in queries:
            elapsed = 0
            for _ in range(steps):
                elapsed += cost[point]
                point = nxt[point]
            answers.append((point, elapsed))
        return tuple(answers)

    # Every wing of at least 24 stops ends in a room returning to its
    # closet. A shorter wing can occur only as the entire input.
    boundaries = [n]
    end = n
    while end:
        end = nxt[end - 1] if end >= 24 else 0
        boundaries.append(end)
    boundaries.reverse()

    # Use sparse storage when even visiting one full wing per request
    # would touch only a small part of the building.
    sparse = n > 1024 * len(queries)
    if sparse:
        owner = dict.fromkeys(start for start, _ in queries)
        phase = {}
        clock = {}
    else:
        owner = [None] * n
        phase = [0] * n
        clock = [0] * n

    answers = []
    for start, steps in queries:
        lap = owner[start]
        if lap is None:
            right = bisect_right(boundaries, start)
            base, stop = boundaries[right - 1], boundaries[right]
            lap = _index_wing(nxt, cost, base, stop, phase, clock)
            if sparse:
                owner.update(dict.fromkeys(range(base, stop), lap))
            else:
                owner[base:stop] = [lap] * (stop - base)

        position = phase[start] + steps
        if position < 0:
            # The walk ends before the closet, within one consecutive run.
            end = start + steps
            elapsed = clock[end] - clock[start]
        else:
            cycle, period, seconds = lap
            rounds, index = divmod(position, period)
            end = cycle[index]
            elapsed = rounds * seconds + clock[end] - clock[start]
        answers.append((end, elapsed))
    return tuple(answers)

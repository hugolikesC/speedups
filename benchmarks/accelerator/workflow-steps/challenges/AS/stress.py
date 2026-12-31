"""Walks that arrive at a cycle, take one more step or return exactly."""

LIMIT = 10**15


def _boundaries(routes):
    """Interleave starts and repeat each exact entrance out of order."""
    groups = []
    for start, depth, period in routes:
        steps = (
            depth + 1, max(0, depth - 1), depth, 0,
            depth + period - 1, depth + period + 1, depth + period,
            LIMIT, depth,
        )
        groups.append(tuple((start, k) for k in steps))
    return tuple(pair for row in zip(*groups) for pair in row)


def _walk(nxt, cost, start, remaining):
    # Record time left and balance at first arrival. A second arrival
    # gives both the duration and the signed change of a complete lap.
    seen = {}
    x, total = start, 0
    while remaining and x not in seen:
        seen[x] = remaining, total
        remaining -= 1
        total += cost[x]
        x = nxt[x]
    if remaining:
        earlier, balance = seen[x]
        turns, residue = divmod(remaining, earlier - remaining)
        total += turns * (total - balance)
        for _ in range(residue):
            total += cost[x]
            x = nxt[x]
    return x, total


def _traced(label, nxt, cost, queries):
    answers = tuple(_walk(nxt, cost, start, steps) for start, steps in queries)
    return label, tuple(nxt), tuple(cost), queries, answers


def _cheap():
    # From zero the first departure pays one. Arrival at state two
    # does not yet charge its two units.
    queries = ((0, 1), (0, 0), (2, 1), (0, 2), (0, 3), (0, 1), (1, 0), (2, 0), (1, 1))
    answers = ((2, 1), (0, 0), (1, 2), (1, 3), (2, 2), (2, 1), (1, 0), (2, 0), (2, -1))
    return "one step into a pair", (2, 2, 1), (1, -1, 2), queries, answers


def _inside():
    # The five rotations have the same zero lap cost but distinct prefixes.
    queries = _boundaries((start, 0, 5) for start in (4, 2, 0, 1, 3))
    return _traced("already on the ring", (2, 3, 4, 0, 1),
                   (-37, -1000000, 0, 37, 1000000), queries)


def _ramp():
    # Descending from 4096 cancels every tail charge by the first arrival
    # at zero. The first million-unit loss comes one step later.
    nxt = (0,) + tuple(range(4096))
    cost = (-1000000,) + tuple(2 * i - 4097 for i in range(1, 4097))
    queries = _boundaries((s, s, 1) for s in (4096, 257, 0, 4095, 1, 2048, 65))
    answers = []
    for start, steps in queries:
        taken = min(start, steps)
        tail = taken * (2 * start - taken - 4096)
        answers.append((start - taken, tail - (steps - taken) * 1000000))
    return "balanced ramp to sink", nxt, cost, queries, tuple(answers)


def _shared():
    # The two tails join at 4. Its charge is the opposite of the cost
    # at the entrance 2. The two incoming balances differ by one.
    nxt = (1, 2, 3, 0, 2, 4, 4, 5, 6, 7, 8)
    cost = (5, 37, -1000000, -41, 1000000, 7, -13, 0, 31, -6, -18)
    queries = _boundaries(((9, 4, 4), (10, 4, 4), (4, 1, 4), (2, 0, 4), (7, 3, 4)))
    return _traced("last shared step", nxt, cost, queries + ((9, 2), (10, 2)))


def _rotations():
    nxt = [1, 2, 3, 4, 5, 6, 0]
    cost = [10, -80, 20, 30, -50, 60, 13]
    routes = []
    for depth, entry in ((1, 2), (63, 5), (64, 4), (65, 1), (127, 6), (128, 0), (129, 3)):
        start = len(nxt)
        routes.append((start, depth, 7))
        nxt.extend(range(start + 1, start + depth))
        nxt.append(entry)
        cost.extend([17 * (entry - 3)] * depth)
        cost[-1] += 101
    return _traced("seven entry phases", nxt, cost, _boundaries(routes))


def _coincident():
    # From each component's initial state the first repeat is at step 64.
    # Neither the entrance depth nor the lap duration is shared.
    nxt, cost, routes = [], [], []
    for depth, charge in ((32, -13), (31, 17), (33, -1)):
        start = len(nxt)
        entry = start + depth
        nxt.extend(range(start + 1, start + 64))
        nxt.append(entry)
        cost.extend([charge] * 64)
        cost[entry] = 1000000
        cost[-1] = -1000000
        routes.extend(((start, depth, 64 - depth), (entry - 1, 1, 64 - depth)))
    return _traced("same first repeat", nxt, cost, _boundaries(routes))


def _long_lap():
    # All interior ring charges vanish. The first and last departures
    # nearly cancel, leaving a loss of just one per complete lap.
    period = 4093
    nxt = tuple(range(1, period + 1)) + (1,)
    cost = (1000000, -1000000) + (0,) * (period - 2) + (999999,)
    queries = _boundaries(((0, 1, period), (period, 0, period)))
    return _traced("long quiet lap", nxt, cost, queries)


def _ceiling():
    depth, period = 149, 37
    nxt = tuple(range(1, depth + period)) + (depth,)
    cost = (-1000000,) * depth + (1000000,) + (999999,) * (period - 2) + (999998,)
    queries = _boundaries(((0, depth, period),))
    queries += tuple((0, LIMIT - delta) for delta in (38, 37, 36, 2, 1, 0))
    answers = []
    for _, steps in queries:
        if steps < depth:
            answers.append((steps, -1000000 * steps))
        else:
            elapsed = steps - depth
            phase = elapsed % period
            # The first charge exceeds the mean by one. Only the last
            # charge compensates, so every nonempty partial lap gains one.
            total = -1000000 * depth + 999999 * elapsed + (1 if phase else 0)
            answers.append((depth + phase, total))
    return "return at the limit", nxt, cost, queries, tuple(answers)


def cases():
    return (_cheap(), _inside(), _ramp(), _shared(), _rotations(),
            _coincident(), _long_lap(), _ceiling())

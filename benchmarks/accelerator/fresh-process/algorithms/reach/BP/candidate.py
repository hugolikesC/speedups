"""Batch reachability by lazy reverse search and two-sided pivot partitions."""


def _forward(graph, source, target, seen, tick):
    """Answer a real request and charge the adjacency rows it examined."""
    todo = [source]
    seen[source] = tick
    work = 0
    for u in todo:
        edges = graph[u]
        work += 1 + len(edges)
        if target is not None and target in edges:
            return True, work
        for v in edges:
            if seen[v] != tick:
                seen[v] = tick
                todo.append(v)
    return False, work


def _shared(graph, pending, answers, seen, tick, side):
    """A common source, or a common target in the transpose, needs one flood."""
    root = pending[0][side]
    if any(pair[side] != root for pair in pending):
        return False
    _forward(graph, root, None, seen, tick)
    other = 1 - side
    for pair in pending:
        answers[pair] = seen[pair[other]] == tick
    return True


def _meet(graph, reverse, source, target, region, seen, tick):
    """Explore from both ends, choosing the stack with less pending edge work."""
    start_part, end_part = region[source], region[target]
    left, right = [source], [target]
    cost, other = len(graph[source]), len(reverse[target])
    a, b = tick, -tick
    seen[source], seen[target] = a, b
    while cost and other:
        if cost > other:
            left, right = right, left
            graph, reverse = reverse, graph
            cost, other = other, cost
            a, b = b, a
        edges = graph[left.pop()]
        cost -= len(edges)
        for v in edges:
            mark = seen[v]
            if mark == b:
                return True
            if mark != a and (region[v] == start_part or region[v] == end_part):
                seen[v] = a
                if graph[v]:
                    left.append(v)
                    cost += len(graph[v])
    return False


def _flood(graph, pivot, region, flags, bit):
    part = region[pivot]
    flags[pivot] |= bit
    todo = [pivot]
    for u in todo:
        for v in graph[u]:
            if not flags[v] & bit and region[v] == part:
                flags[v] |= bit
                todo.append(v)
    return todo


def _split(graph, reverse, pivot, batch, answers, region, flags, label):
    # Flags 1 and 2 mean reachable from and able to reach the pivot.
    below = _flood(graph, pivot, region, flags, 1)
    above = _flood(reverse, pivot, region, flags, 2)
    groups = ([], [], [])
    crossing = []
    for pair in batch:
        s, t = pair
        x, y = flags[s], flags[t]
        if x & 2 and y & 1:
            answers[pair] = True
        elif x == y:
            groups[x].append(pair)
        elif (x == 2 and y == 0) or (x == 0 and y == 1):
            crossing.append(pair)
        # All other pairs contradict transitivity and stay false.

    # The unrelated group keeps its label. The pivot's component retires.
    for v in below:
        region[v] = label + 1
        flags[v] = 0
    for v in above:
        region[v] = -1 if region[v] == label + 1 else label + 2
        flags[v] = 0
    return groups, crossing


def _batch(graph, pending, answers, seen, tick):
    reverse = [[] for _ in graph]
    for u, edges in enumerate(graph):
        for v in edges:
            reverse[v].append(u)
    if _shared(reverse, pending, answers, seen, tick + 1, 1):
        return

    region = [0] * len(graph)
    flags = bytearray(len(graph))
    jobs = [(0, [p for p in pending if reverse[p[1]]])]
    label = 0
    while jobs:
        depth, batch = jobs.pop()
        if len(batch) >= 16 and depth < 16:
            pivot = batch[len(batch) // 2][depth & 1]
            groups, batch = _split(graph, reverse, pivot, batch, answers,
                                   region, flags, label)
            label += 2
            for group in groups:
                if group:
                    jobs.append((depth + 1, group))
        # Resolve crossing pairs before splitting their regions again.
        for pair in batch:
            tick += 1
            answers[pair] = _meet(graph, reverse, *pair, region, seen, tick)


def solve(graph, requests):
    if not requests:
        return ()
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        s, t = first
        if s == t or (len(graph[s]) <= 16 and t in graph[s]):
            return (True,) * len(requests)
        if not graph[s]:
            return (False,) * len(requests)
        answer, _ = _forward(graph, s, t, bytearray(len(graph)), 1)
        return (answer,) * len(requests)
    answers = dict.fromkeys(requests, False)
    pending = []
    for pair in answers:
        s, t = pair
        if s == t or (len(graph[s]) <= 16 and t in graph[s]):
            answers[pair] = True
        elif graph[s]:
            pending.append(pair)

    if pending:
        seen = bytearray(len(graph)) if len(pending) <= 3 else [0] * len(graph)
        budget = len(graph)
        tick = 0
        # Each unresolved search must visit at least one vertex and one edge.
        # With three or fewer pairs left we always avoid building the transpose.
        while pending and (budget > 2 * len(pending) or len(pending) <= 3):
            pair = pending.pop()
            tick += 1
            answers[pair], cost = _forward(graph, *pair, seen, tick)
            budget -= cost
        if pending and not _shared(graph, pending, answers, seen, tick + 1, 0):
            _batch(graph, pending, answers, seen, tick)

    if len(answers) == len(requests):
        return tuple(answers.values())
    return tuple(map(answers.__getitem__, requests))

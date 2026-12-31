"""Batch directed reachability from the end with fewer distinct vertices."""


def _transpose(graph):
    back = [[] for _ in graph]
    for u, edges in enumerate(graph):
        for v in edges:
            back[v].append(u)
    return back


def _search(graph, root, group, other, marks, turn):
    # A negative stamp means requested but not yet found in this search.
    wanted = -turn
    for pair in group:
        marks[pair[other]] = wanted
    left = len(group)
    marks[root] = turn
    queue = [root]
    work = 0
    for u in queue:
        edges = graph[u]
        work += 1 + len(edges)
        for v in edges:
            old = marks[v]
            if old == turn:
                continue
            marks[v] = turn
            if old == wanted:
                left -= 1
                if not left:
                    return work
            queue.append(v)
    return work


def _components(graph, back):
    # Iterative Kosaraju. A negative stack entry is a vertex exit event.
    seen = bytearray(len(graph))
    order = []
    for root in range(len(graph)):
        if seen[root]:
            continue
        stack = [root]
        while stack:
            u = stack.pop()
            if u < 0:
                order.append(~u)
            elif not seen[u]:
                seen[u] = 1
                stack.append(~u)
                stack.extend(graph[u])

    # In this order every external predecessor is already assigned.
    owner = [-1] * len(graph)
    parents = []
    for root in reversed(order):
        if owner[root] >= 0:
            continue
        index = len(parents)
        parents.append([])
        queue = [root]
        owner[root] = index
        for v in queue:
            for u in back[v]:
                p = owner[u]
                if p < 0:
                    owner[u] = index
                    queue.append(u)
                elif p != index:
                    parents[index].append(p)
    return owner, parents


def _propagate(graph, back, groups, other, answers):
    if back is None:
        back = _transpose(graph)
    owner, parents = _components(graph, back)
    # A fixed bit width bounds storage even with many different roots.
    width = 1024
    for start in range(0, len(groups), width):
        block = groups[start:start + width]
        masks = [0] * len(parents)
        for bit, (root, _) in enumerate(block):
            masks[owner[root]] |= 1 << bit
        for i, incoming in enumerate(parents):
            mask = masks[i]
            for p in incoming:
                mask |= masks[p]
            masks[i] = mask
        for bit, (_, group) in enumerate(block):
            flag = 1 << bit
            for pair in group:
                answers[pair] = bool(masks[owner[pair[other]]] & flag)


def solve(graph, requests):
    """Return a bool for every pair, including repeated and reflexive pairs."""
    if not requests:
        return ()
    answers = dict.fromkeys(requests, False)
    sources, targets = {}, {}
    for pair in answers:
        s, t = pair
        if s == t or (len(graph[s]) <= 8 and t in graph[s]):
            answers[pair] = True
        elif graph[s]:
            sources.setdefault(s, []).append(pair)
            targets.setdefault(t, []).append(pair)

    if len(targets) < len(sources):
        groups, other = targets, 0
        graph, back = _transpose(graph), graph
    else:
        groups, other = sources, 1
        back = None
    del sources, targets

    if groups:
        marks = [0] * len(graph)
        # Defer counting edges until the searches could have crossed the budget.
        budget = 4 * len(graph)
        counted_edges = False
        jobs = iter(groups.items())
        for turn, (root, group) in enumerate(jobs, 1):
            budget -= _search(graph, root, group, other, marks, turn)
            for pair in group:
                answers[pair] = marks[pair[other]] == turn
            if budget <= 0 and len(groups) - turn > 4:
                if not counted_edges:
                    budget += 4 * sum(map(len, graph))
                    counted_edges = True
                if budget <= 0:
                    _propagate(graph, back, list(jobs), other, answers)
                    break

    if len(answers) == 1:
        return (answers[requests[0]],) * len(requests)
    return tuple(map(answers.__getitem__, requests))

"""Batch reachability using sink-first components and selected endpoint bits."""


def _visit(graph, start, stop=-1):
    reached = bytearray(len(graph))
    reached[start] = 1
    stack = [start]
    while stack:
        for v in graph[stack.pop()]:
            if not reached[v]:
                reached[v] = 1
                if v == stop:
                    return reached
                stack.append(v)
    return reached


def _condense(graph, starts):
    # Path-based DFS. A root records the starts of its live vertices, its
    # outgoing arcs and the interval of components discovered below it.
    component = [-1] * len(graph)
    position = [-1] * len(graph)
    live, roots, arcs = [], [], []
    dag, lowest, covered = [], [], []
    for start in starts:
        if component[start] >= 0:
            continue
        events = [start]
        while events:
            u = events.pop()
            if u >= 0:
                if component[u] >= 0:
                    arcs.append(component[u])
                elif position[u] >= 0:
                    # A return to a live vertex joins all intervening roots.
                    while roots[-1][0] > position[u]:
                        roots.pop()
                else:
                    position[u] = len(live)
                    roots.append((len(live), len(arcs), len(dag)))
                    live.append(u)
                    events.append(~u)
                    events.extend(graph[u])
                continue

            if position[~u] != roots[-1][0]:
                continue
            begin, cut, first = roots.pop()
            c = len(dag)
            while len(live) > begin:
                component[live.pop()] = c
            edges = arcs[cut:]
            del arcs[cut:]
            if live:
                arcs.append(c)  # The DFS parent reaches this new component.
            dag.append(edges)

            # Every component closed since this root opened is reachable.
            # Extend the guaranteed interval when a child touches it.
            low = first
            for v in edges:
                if lowest[v] < low:
                    low = lowest[v]
                if v + 1 >= first and covered[v] < first:
                    first = covered[v]
            lowest.append(low)
            covered.append(first)
    return component, dag, lowest, covered


def _propagate(dag, batch, forward, bound):
    bits = [0] * len(dag)
    for j, u in enumerate(batch):
        bits[u] = 1 << j
    # All arcs decrease component IDs. No path to a requested endpoint
    # can return after crossing the bound in the propagation direction.
    if forward:
        for u in range(batch[0], bound, -1):
            mask = bits[u]
            if mask:
                for v in dag[u]:
                    bits[v] |= mask
    else:
        for u in range(batch[0] + 1, bound + 1):
            mask = bits[u]
            for v in dag[u]:
                mask |= bits[v]
            bits[u] = mask
    return bits


def solve(graph, requests):
    if not requests:
        return ()
    if requests[0] == requests[-1] and requests.count(requests[0]) == len(requests):
        s, t = requests[0]
        found = s == t or bool(graph[s] and _visit(graph, s, t)[t])
        return (found,) * len(requests)

    starts = {s for s, t in requests if s != t and graph[s]}
    if len(starts) <= 3:
        rows = {s: _visit(graph, s) for s in starts}
        return tuple(s == t or (s in rows and bool(rows[s][t])) for s, t in requests)

    target = requests[0][1]
    if requests[-1][1] == target and all(t == target for _, t in requests):
        incoming = [[] for _ in graph]
        for u, edges in enumerate(graph):
            for v in edges:
                incoming[v].append(u)
        reached = _visit(incoming, target)
        return tuple(bool(reached[s]) for s, _ in requests)

    owner, dag, lowest, covered = _condense(graph, starts)
    if len(dag) == 1 and -1 not in owner:
        return (True,) * len(requests)
    answers = [False] * len(requests)
    groups, targets = {}, set()
    for i, (s, t) in enumerate(requests):
        a, b = owner[s], owner[t]
        if a == b:
            answers[i] = a >= 0 or s == t  # Two unseen vertices share only a sentinel.
        elif a > b >= 0 and b >= lowest[a]:
            if b >= covered[a] or b == lowest[a]:
                answers[i] = True
            else:
                groups.setdefault(a, []).append(i)
                targets.add(b)
    if not groups:
        return tuple(answers)

    forward = len(groups) <= len(targets)
    if forward:
        bound, other = min(targets), 1
    else:
        bound, other = max(groups), 0
        reverse = {b: [] for b in targets}
        for indices in groups.values():
            for i in indices:
                reverse[owner[requests[i][1]]].append(i)
        groups = reverse

    nodes = sorted(groups, reverse=forward)
    for offset in range(0, len(nodes), 4096):
        batch = nodes[offset:offset + 4096]
        bits = _propagate(dag, batch, forward, bound)
        for j, u in enumerate(batch):
            flag = 1 << j
            for i in groups[u]:
                answers[i] = bool(bits[owner[requests[i][other]]] & flag)
    return tuple(answers)

"""Incremental reachability masks on a stack of open components."""

# Limit the bit budget for the reachability rows, apart from object overhead.
_ROW_BITS = 1 << 26


def _bfs(graph, requests, reverse=False):
    if reverse:
        incoming = [[] for _ in graph]
        for u, edges in enumerate(graph):
            for v in edges:
                incoming[v].append(u)
        graph = incoming

    missing = {}
    for s, t in requests:
        if s != t:
            if reverse:
                s, t = t, s
            if s not in missing:
                missing[s] = set()
            missing[s].add(t)

    # A root is searched once, so its ID is also a unique visit stamp.
    seen = [-1] * len(graph)
    for root, targets in missing.items():
        queue = [root]
        seen[root] = root
        for u in queue:
            for v in graph[u]:
                if seen[v] != root:
                    seen[v] = root
                    if v in targets:
                        targets.remove(v)
                        if not targets:
                            break
                    queue.append(v)
            if not targets:
                break

    if reverse:
        return tuple(s == t or s not in missing[t] for s, t in requests)
    return tuple(s == t or t not in missing[s] for s, t in requests)


def _closure(graph, sources, bits, full):
    finished = [None] * len(graph)
    position = [-1] * len(graph)
    # Each root marks the start of one component in the active list.
    active, roots, masks, frames = [], [], [], []

    def enter(u):
        position[u] = len(active)
        roots.append(len(active))
        active.append(u)
        masks.append(bits[u])
        frames.append((u, iter(graph[u])))

    for start in sources:
        if finished[start] is not None:
            continue
        enter(start)
        while frames and masks[-1] != full:
            u, edges = frames[-1]
            for v in edges:
                known = finished[v]
                if known is not None:
                    masks[-1] |= known
                elif position[v] < 0:
                    enter(v)
                    break
                elif position[v] < roots[-1]:
                    # The edge closes a cycle through all intervening roots.
                    while roots[-1] > position[v]:
                        roots.pop()
                        joined = masks.pop()
                        masks[-1] |= joined
                else:
                    continue
                if masks[-1] == full:
                    break
            else:
                frames.pop()
                if roots[-1] == position[u]:
                    boundary = roots.pop()
                    row = masks.pop()
                    while len(active) > boundary:
                        finished[active.pop()] = row
                    if masks:
                        masks[-1] |= row

        # Every open ancestor reaches the current component. If it reaches
        # every requested destination, no unexamined edge can add an answer.
        if frames:
            for u in active:
                finished[u] = full
            active.clear()
            roots.clear()
            masks.clear()
            frames.clear()
    return finished


def solve(graph, requests):
    if not requests:
        return ()
    first = requests[0]
    if first == requests[-1] and requests.count(first) == len(requests):
        s, t = first
        if s == t or t in graph[s]:
            return (True,) * len(requests)
        if not graph[s]:
            return (False,) * len(requests)
        return _bfs(graph, (first,)) * len(requests)

    sources = {s for s, t in requests if s != t and graph[s]}
    if not sources:
        return tuple(s == t for s, t in requests)
    if len(sources) <= 2:
        return _bfs(graph, requests)

    goals = {t for s, t in requests if s != t and graph[s]}
    width = _ROW_BITS // len(graph)
    if len(goals) > width:
        smaller = min(len(sources), len(goals))
        # Avoid splitting when the number of passes approaches the BFS count.
        if not width or 4 * len(requests) > smaller * width:
            return _bfs(graph, requests, len(goals) < len(sources))
        # A chunk has at most width goals, so splitting is only one level deep.
        answers = []
        for start in range(0, len(requests), width):
            answers.extend(solve(graph, requests[start:start + width]))
        return tuple(answers)

    bits = [0] * len(graph)
    for i, t in enumerate(goals):
        bits[t] = 1 << i
    rows = _closure(graph, sources, bits, (1 << len(goals)) - 1)
    return tuple(s == t or bool(rows[s] and rows[s] & bits[t]) for s, t in requests)

"""Directed reachability by propagating batches of source bits."""


def _condense(graph, sources):
    # Zero is unseen and -k marks position k in active, counting from one.
    # Positive IDs name closed strongly connected components in sink-first order.
    label = [0] * len(graph)
    dag = [()]
    active, roots, exits = [], [], []
    for source in sources:
        if label[source]:
            continue
        active.append(source)
        roots.append(1)
        label[source] = -1
        frames = [(source, iter(graph[source]), 0)]
        while frames:
            u, neighbors, base = frames[-1]
            for v in neighbors:
                code = label[v]
                if code > 0:
                    exits.append(code)
                elif code < 0:
                    # The path to an active vertex joins the intervening roots.
                    while roots[-1] > -code:
                        roots.pop()
                else:
                    active.append(v)
                    roots.append(len(active))
                    label[v] = -len(active)
                    frames.append((v, iter(graph[v]), len(exits)))
                    break
            else:
                frames.pop()
                if roots[-1] != -label[u]:
                    continue
                first = roots.pop()
                component = len(dag)
                while len(active) >= first:
                    label[active.pop()] = component

                # A closed child leaves just its own ID for its parent.
                if len(exits) == base:
                    dag.append(())
                else:
                    links = exits[base:]
                    del exits[base:]
                    # Parallel links repeat the same OR. Collapse long lists.
                    dag.append(tuple(set(links)) if len(links) > 4 else links)
                if frames:
                    exits.append(component)
    return label, dag


def _few(graph, requests, sources):
    found = {}
    goal = requests[0][1] if len(requests) == 1 else -1
    for source in sources:
        seen = bytearray(len(graph))
        seen[source] = 1
        queue = [source]
        for u in queue:
            for v in graph[u]:
                if not seen[v]:
                    if v == goal:
                        return (True,)
                    seen[v] = 1
                    queue.append(v)
        found[source] = seen
    return tuple(s == t or (s in found and bool(found[s][t])) for s, t in requests)


def solve(graph, requests):
    if not requests:
        return ()
    sources = {s for s, t in requests if s != t and graph[s]}
    if not sources:
        return tuple(s == t for s, t in requests)
    if len(sources) <= 3:
        return _few(graph, requests, sources)

    label, dag = _condense(graph, sources)
    if len(dag) == 2 and 0 not in label:
        return (True,) * len(requests)
    answers = [False] * len(requests)
    pending = {}
    targets = set()
    for pos, (s, t) in enumerate(requests):
        a, b = label[s], label[t]
        if s == t or (a != 0 and a == b):
            answers[pos] = True
        elif a > b > 0 and dag[a]:
            pending.setdefault(a, []).append((pos, b))
            targets.add(b)

    if not pending:
        return tuple(answers)
    # Cap the logical mask array at four MiB or 64 bits per component.
    width = min(4096, max(64, (1 << 25) // len(dag)))
    bottom = min(targets)
    if len(targets) <= width and len(targets) * 2 < len(pending):
        # Targets act as sources on the reverse graph. Pull their bits
        # from successors to avoid constructing a second adjacency list.
        flags = {v: 1 << i for i, v in enumerate(targets)}
        masks = [0] * (max(pending) + 1)
        for u in range(bottom, len(masks)):
            bits = flags.get(u, 0)
            for v in dag[u]:
                bits |= masks[v]
            masks[u] = bits
        for source, queries in pending.items():
            bits = masks[source]
            for pos, target in queries:
                answers[pos] = bool(bits & flags[target])
        return tuple(answers)

    # Later batches can omit the high IDs processed by earlier batches.
    starts = sorted(pending, reverse=True)
    for offset in range(0, len(starts), width):
        batch = starts[offset:offset + width]
        masks = [0] * (batch[0] + 1)
        for bit, source in enumerate(batch):
            masks[source] = 1 << bit
        # All links lead to lower IDs. Parents have finished before each visit.
        for u in range(batch[0], bottom, -1):
            bits = masks[u]
            if bits:
                for v in dag[u]:
                    masks[v] |= bits
        for bit, source in enumerate(batch):
            flag = 1 << bit
            for pos, target in pending[source]:
                answers[pos] = bool(masks[target] & flag)
    return tuple(answers)

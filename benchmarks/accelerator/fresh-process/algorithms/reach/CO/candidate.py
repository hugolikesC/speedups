"""Batched directed reachability with reverse topological intervals."""

from collections import defaultdict
from itertools import chain


def _walk(graph, source, stop=None):
    seen = bytearray(len(graph))
    seen[source] = 1
    queue = [source]
    for u in queue:
        for v in graph[u]:
            if not seen[v]:
                seen[v] = 1
                if v == stop:
                    return seen
                queue.append(v)
    return seen


def _index(graph, sources):
    """Return component IDs, the collapsed graph and two reachability bounds."""
    # Path-based SCC search. Labels are -1 for unseen vertices, -2-i for
    # vertices at pending position i, and nonnegative for closed components.
    label = [-1] * len(graph)
    dag, first, floor, linked = [], [], [], []
    for source in sources:
        if label[source] >= 0:
            continue
        pending = [source]
        roots = [(0, len(dag))]
        label[source] = -2
        stack = [(source, iter(graph[source]))]
        while stack:
            u, children = stack[-1]
            for v in children:
                mark = label[v]
                if mark == -1:
                    depth = len(pending)
                    roots.append((depth, len(dag)))
                    pending.append(v)
                    label[v] = -2 - depth
                    stack.append((v, iter(graph[v])))
                    break
                if mark < 0:
                    # A path back into pending joins all intervening roots.
                    while roots[-1][0] > -2 - mark:
                        roots.pop()
            else:
                stack.pop()
                depth, start = roots[-1]
                if -2 - label[u] != depth:
                    continue
                roots.pop()
                c = len(dag)
                if len(pending) == depth + 1:
                    label[pending.pop()] = c
                    outgoing = graph[u]
                else:
                    members = pending[depth:]
                    del pending[depth:]
                    for x in members:
                        label[x] = c
                    outgoing = chain.from_iterable(map(graph.__getitem__, members))

                # Every component closed since this root opened is reachable.
                edges = []
                linked.append(c)  # Suppress self-loops and duplicate arcs.
                least = start
                for y in outgoing:
                    d = label[y]
                    if linked[d] == c:
                        continue
                    linked[d] = c
                    edges.append(d)
                    if floor[d] < least:
                        least = floor[d]
                    # Merge a successor's certified interval if there is no gap.
                    if d >= start - 1 and first[d] < start:
                        start = first[d]
                dag.append(edges)
                first.append(start)
                floor.append(least)
    return label, dag, first, floor


def _resolve(dag, groups, forward, answers):
    # Aim for 8 MiB of mask payload, with a fixed ceiling and a 64-bit minimum.
    anchors = sorted(groups, reverse=forward)
    width = min(4096, max(64, (8 * 1024 * 1024 * 8) // len(dag)))
    for offset in range(0, len(anchors), width):
        batch = anchors[offset:offset + width]
        masks = [0] * len(dag)
        for i, c in enumerate(batch):
            masks[c] = 1 << i
        # Push source bits along edges, or collect target bits from successors.
        if forward:
            for c in range(batch[0], -1, -1):
                bits = masks[c]
                if bits:
                    for d in dag[c]:
                        masks[d] |= bits
        else:
            for c in range(batch[0] + 1, len(dag)):
                bits = masks[c]
                for d in dag[c]:
                    bits |= masks[d]
                masks[c] = bits
        for i, c in enumerate(batch):
            bit = 1 << i
            for position, other in groups[c]:
                answers[position] = bool(masks[other] & bit)


def _batch(graph, requests):
    if len(requests) <= 2:
        return tuple(s == t or bool(_walk(graph, s, t)[t]) for s, t in requests)

    sources = {s for s, t in requests if s != t and graph[s]}
    if len(sources) <= 3:
        seen = {s: _walk(graph, s) for s in sources}
        return tuple(s == t or bool(graph[s] and seen[s][t]) for s, t in requests)

    target = next(iter(requests))[1]
    if all(t == target for _, t in requests):
        incoming = [[] for _ in graph]
        for u, row in enumerate(graph):
            for v in row:
                incoming[v].append(u)
        seen = _walk(incoming, target)
        return tuple(bool(seen[s]) for s, _ in requests)

    label, dag, first, floor = _index(graph, sources)
    answers = [False] * len(requests)
    pending = defaultdict(list)
    targets = set()
    for pos, (s, t) in enumerate(requests):
        a, b = label[s], label[t]
        if a < 0:
            answers[pos] = s == t
        elif floor[a] <= b <= a:
            if b >= first[a] or b == floor[a]:
                answers[pos] = True
            else:
                pending[a].append((pos, b))
                targets.add(b)

    if pending:
        forward = len(pending) <= len(targets)
        if not forward:
            reverse = defaultdict(list)
            for a, entries in pending.items():
                for pos, b in entries:
                    reverse[b].append((pos, a))
            pending = reverse
        _resolve(dag, pending, forward, answers)
    return tuple(answers)


def solve(graph, requests):
    # Sampling changes only whether we coalesce equal pairs.
    n = len(requests)
    if n >= 128 and len(set(requests[::(n + 63) // 64])) <= 32:
        lookup = dict.fromkeys(requests)
        lookup.update(zip(lookup, _batch(graph, lookup)))
        return tuple(map(lookup.__getitem__, requests))
    return _batch(graph, requests)

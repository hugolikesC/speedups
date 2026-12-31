"""Ask whether nearby documentation pages can reach each other by links."""

from collections import deque

EDGE_LIMIT = 49_152
PAIR_LIMIT = 512


def _targets(source, links):
    seen = {source}
    for target in links:
        if target not in seen:
            seen.add(target)
            yield target


def _graph(docs):
    rows = [[] for _ in docs]
    pending = deque(
        (i, _targets(i, links))
        for i, (_, _, links) in enumerate(docs) if links
    )
    remaining = EDGE_LIMIT
    while remaining and pending:
        source, targets = pending.popleft()
        target = next(targets, None)
        if target is not None:
            rows[source].append(target)
            remaining -= 1
            pending.append((source, targets))
    return tuple(tuple(row) for row in rows)


def _pairs(docs, graph):
    # Direction is ignored only while finding pages around a common neighbor.
    adjacent = [set(row) for row in graph]
    for source, row in enumerate(graph):
        for target in row:
            adjacent[target].add(source)

    readable = tuple(bool(body) and not body.isspace() for _, body, _ in docs)
    missing = len(graph)
    best = [missing] * len(graph)
    for neighbors in adjacent:
        # IDs follow relative path order. Keep the first later eligible page
        # across all shared neighbors, skipping any directly linked pair.
        pages = sorted(i for i in neighbors if readable[i])
        for pos, source in enumerate(pages):
            for j in range(pos + 1, len(pages)):
                target = pages[j]
                if target >= best[source]:
                    break
                if target not in adjacent[source]:
                    best[source] = target
                    break

    pairs = tuple((s, t) for s, t in enumerate(best) if t != missing)
    if len(pairs) > PAIR_LIMIT:
        last = len(pairs) - 1
        pairs = tuple(pairs[i * last // (PAIR_LIMIT - 1)] for i in range(PAIR_LIMIT))
    return pairs


def build(docs):
    """Return the retained directed graph and both directions of each pair."""
    graph = _graph(docs)
    pairs = _pairs(docs, graph)
    requests = tuple(direction for s, t in pairs for direction in ((s, t), (t, s)))
    return graph, requests

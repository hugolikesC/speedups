"""Synthetic bills of materials for a factory with several product lines."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    ids = list(range(n))
    rng.shuffle(ids)
    graph = [[] for _ in range(n)]
    assemblies = []

    # Common stock comes first in design order, before the separate lines.
    stock = n // 10
    start = stock
    while start < n:
        stop = min(n, start + rng.randrange(48, 145))
        first = start + max(1, (stop - start) // 5)
        for i in range(first, stop):
            source = ids[i]
            assemblies.append((source, start, stop))
            parts = graph[source]
            parts.append(ids[rng.randrange(max(start, i - 8), i)])
            # Separate slots can refer to the same part.
            for _ in range(rng.randrange(1, 5)):
                if stock and rng.randrange(5) == 0:
                    parts.append(ids[rng.randrange(stock)])
                else:
                    parts.append(ids[rng.randrange(start, i)])

        # A stale revision link can refer back to a parent or to itself.
        if first + 8 < stop and rng.randrange(2):
            parent = ids[rng.randrange(first + 8, stop)]
            source = graph[parent][0] if rng.randrange(5) else parent
            graph[source].append(parent)
        start = stop

    if not assemblies:
        assemblies.append((ids[0], 0, n))

    requests = []
    for i in range(q):
        slot = i % len(assemblies)
        if slot == 0:
            rng.shuffle(assemblies)
        source, start, stop = assemblies[slot]
        kind = rng.randrange(5)
        if kind < 2:
            target = source
            for _ in range(rng.randrange(1, 7)):
                if not graph[target]:
                    break
                target = rng.choice(graph[target])
        elif kind < 4:
            target = ids[rng.randrange(start, stop)]
        else:
            target = rng.randrange(n)
        requests.append((source, target))

    return tuple(map(tuple, graph)), tuple(requests)

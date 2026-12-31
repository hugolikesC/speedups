"""Directed reachability with repeated pairs and exchanged endpoint groups."""


def _paired(name, graph, unique, replay=None):
    if replay is None:
        replay = unique[1::2] + unique[::2] + unique[::-2]
    requests = unique + replay
    yield name + "_in", graph, requests

    incoming = [[] for _ in graph]
    for u, neighbors in enumerate(graph):
        for v in neighbors:
            incoming[v].append(u)
    transpose = tuple(tuple(row) for row in incoming)
    swapped = tuple((t, s) for s, t in reversed(requests))
    yield name + "_out", transpose, swapped


def _ring_edges(u):
    # Four vertices form a cycle. Every fourth cycle belongs to the same lane.
    successor = u - u % 4 + (u + 1) % 4
    forward = u + 16 if u + 16 < 4000 else u
    return u, successor, successor, forward


def cases():
    """Yield six graphs, each paired with its transpose."""
    yield from _paired("middle", ((1,), (2,), ()), ((0, 1), (2, 1), (1, 1)))

    # Vertex 3 can reach the second cycle but cannot return from it.
    graph = ((3, 3), (3,), (2,), (1, 4, 4), (5,), (4,), ())
    unique = (
        (0, 3), (4, 3), (3, 6), (1, 3), (5, 3),
        (6, 6), (2, 3), (6, 3), (3, 3),
    )
    yield from _paired("parallel", graph, unique)

    # Two branches have a common root and one directed bridge.
    graph = ((1, 9),) + tuple(
        () if u in (8, 16) else (5, 12) if u == 4 else (u + 1,)
        for u in range(1, 17)
    )
    unique = tuple((u, t) for u in range(17) for t in (7, 15))
    yield from _paired("bridge", graph, unique)

    # Two chains, 96 unique sources and 65 distinct targets.
    graph = tuple((u + 2,) if u < 191 else () for u in range(193))
    unique = tuple((73 * i % 193, 64 + i % 65) for i in range(96))
    yield from _paired("parity", graph, unique)

    # Relabel a long directed path so numerical order cannot answer queries.
    path = tuple((91 + 2053 * i) % 4096 for i in range(4096))
    graph = tuple(
        () if u == path[-1] else ((u + 2053) % 4096,) for u in range(4096)
    )
    starts = (0, 3071, 3072, 4095) + tuple(19 * i for i in range(1, 205))
    unique = tuple((path[i], path[3071]) for i in starts)
    # Keep 208 distinct requests and replay just the first 32 in reverse.
    yield from _paired("deep", graph, unique, replay=unique[:32][::-1])

    graph = tuple(_ring_edges(u) for u in range(4000))
    starts = tuple(16 * (73 * i % 250) + i % 16 for i in range(24))
    unique = tuple((u, t) for u in starts for t in (3072, 3589, 2586, 3999))
    yield from _paired("rings", graph, unique)

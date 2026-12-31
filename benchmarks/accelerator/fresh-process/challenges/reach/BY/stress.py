"""Reachability across one-way links between directed rings."""

from math import gcd


def _all_pairs(n):
    return tuple((s, t) for s in range(n) for t in range(n))


def _rings(name, sizes, bridges, probes=None):
    n = sum(sizes)
    step = n // 3 + 1
    while gcd(step, n) != 1:
        step += 1
    # A coprime stride interleaves vertices without changing the links.
    labels = tuple((i * step + n // 2) % n for i in range(n))
    edges = [[] for _ in range(n)]
    groups = []
    offset = 0
    for size in sizes:
        group = labels[offset:offset + size]
        groups.append(group)
        offset += size
        for i, v in enumerate(group):
            edges[v].append(v)
            if v % 7 == 0:
                edges[v].append(v)
            if size > 1:
                edges[v].append(group[(i + 1) % size])
    for a, b in bridges:
        edges[groups[a][-1]].append(groups[b][0])

    if probes is None:
        requests = _all_pairs(n)
    else:
        pairs = []
        for i, (a, b) in enumerate(probes):
            start = groups[a][(37 * i) % sizes[a]]
            end = groups[b][(-1 - 53 * i) % sizes[b]]
            pairs.extend(((start, end), (end, start)))
        requests = tuple(pairs)
    return name, tuple(map(tuple, edges)), requests


def cases():
    yield "no_queries", ((0,),), ()
    yield "waiting", ((), (1, 1)), _all_pairs(2)
    yield "single_gate", ((0, 1, 1), (1,)), ((1, 0), (0, 1), (1, 1), (0, 0), (1, 0))
    yield "interleaved", ((0, 2), (1, 3), (2, 0, 3), (3, 1)), _all_pairs(4)

    diamond = ((0, 1), (0, 2), (1, 3), (2, 3))
    yield _rings("fork", (2, 3, 2, 3), diamond)
    yield _rings("return_link", (2, 3, 2, 3), diamond + ((3, 1),))

    islands = ((0, 1), (1, 2), (5, 4), (4, 3))
    yield _rings("two_chains", (2, 5, 11, 2, 5, 11), islands, _all_pairs(6))

    turns = tuple((i, i + 1) if i % 2 == 0 else (i + 1, i) for i in range(60))
    probes = tuple((i, i + d) for d in (1, 2) for i in range(61 - d))
    yield _rings("zigzag", (1, 2, 3, 4, 5) * 12 + (1,), turns, probes)

    spokes = tuple(edge for i in range(1, 19) for edge in ((i, 0), (0, i + 18)))
    probes = tuple(pair for i in range(1, 19) for pair in (
        (i, 0), (0, i + 18), (i, i + 18), (i, i % 18 + 1), (i + 18, i % 18 + 19)
    ))
    yield _rings("hub", (61,) + (5,) * 18 + (7,) * 18, spokes, probes)

    probes = ((0, 1), (1, 0), (0, 0), (1, 1)) * 30
    yield _rings("wide_gate", (2048, 2048), ((0, 1),), probes)

    bridges = tuple((i, i + 1) for i in range(2047))
    probes = tuple((7 * i, 2047 - 5 * i) for i in range(120))
    yield _rings("deep_chain", (2,) * 2048, bridges, probes)

    bridges = tuple((base + a, base + b) for base in range(0, 1152, 3)
                    for a, b in diamond)
    probes = tuple(pair for i in range(0, 1080, 27) for pair in (
        (i + 1, i + 2), (i + 1, i + 3), (i + 2, 1152)
    ))
    yield _rings("fork_chain", (3,) * 1153, bridges, probes)

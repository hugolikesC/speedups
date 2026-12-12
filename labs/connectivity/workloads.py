"""Deterministic synthetic weighted networks and fresh query packets."""

from math import isqrt
from random import Random

CASES = ("grid", "clusters", "chain", "ties", "balanced", "fragments")


def _grid(n, rng):
    # Adjacent streets, with occasional more expensive shortcuts.
    side = isqrt(n - 1) + 1
    edges = []
    for i in range(n):
        if i % side and i > 0:
            edges.append((i - 1, i, rng.randrange(1, 26)))
        if i >= side:
            edges.append((i, i - side, rng.randrange(1, 26)))
            if i % side and rng.random() < 0.2:
                edges.append((i, i - side - 1, rng.randrange(19, 37)))
    rng.shuffle(edges)
    return edges


def _clusters(n, rng):
    # Cheap local links, a few high-cost bridges, and repeated parallel links.
    size = max(2, isqrt(n))
    edges = []
    for start in range(0, n, size):
        stop = min(n, start + size)
        for i in range(start, stop):
            if i > start:
                edges.append((i - 1, i, rng.randrange(1, 10)))
            for _ in range(4):
                edges.append((i, rng.randrange(start, stop), rng.randrange(2, 16)))
        if start > 0:
            edges.append((start - 1, start, rng.randrange(25, 50)))
    rng.shuffle(edges)
    return edges


def _balanced(n):
    # Order equal-sized merges before their parents. A logarithmic-depth history.
    edges = []
    stride = 1
    while stride < n:
        for i in range(0, n - stride, 2 * stride):
            edges.append((i, i + stride, stride))
        stride *= 2
    return edges


def _edges(case, n, rng):
    if case == "grid":
        return _grid(n, rng)
    if case == "clusters":
        return _clusters(n, rng)
    if case == "chain":
        # An unbalanced merge tree of depth n-1.
        return [(i, i + 1, i) for i in range(n - 1)]
    if case == "ties":
        # Split the network into two components. Repeated and reversed edges.
        edges = [(i - 1, i, 7) for i in range(1, n) if i != n // 2]
        for _ in range(2 * n):
            i, j = rng.randrange(n), rng.randrange(n)
            if (i < n // 2) == (j < n // 2):
                edges.extend(((i, j, 7), (j, i, 7)))
        rng.shuffle(edges)
        return edges
    if case == "balanced":
        return _balanced(n)
    if case == "fragments":
        # Many tiny components. Most searches can stop at an endpoint.
        return [(i, i + 1, rng.random()) for i in range(0, n - 1, 4)]
    raise ValueError(f"Unknown case {case!r}")


def _query(case, n, rng):
    u, v = rng.randrange(n), rng.randrange(n)
    if case == "grid":
        return u, v, rng.randrange(5, 24)
    if case == "clusters":
        if rng.random() < 0.4:
            size = max(2, isqrt(n))
            start = u - u % size
            v = rng.randrange(start, min(n, start + size))
        return u, v, rng.randrange(1, 55)
    if case == "chain":
        # Far apart. Place some cuts right before the far endpoint becomes active.
        i = rng.randrange(max(1, n // 4))
        j = n - 1 - rng.randrange(max(1, n // 4))
        return i, j, j - rng.randrange(3)
    if case == "ties":
        return u, v, 7
    if case == "balanced":
        return u, v, 1 << rng.randrange((n - 1).bit_length())
    if case == "fragments":
        if rng.random() < 0.1:
            u = 4 * rng.randrange((n + 2) // 4)
            v = u + 1
        return u, v, rng.random()
    raise ValueError(f"Unknown case {case!r}")


def generate(case, n, queries, batches, seed):
    """Return raw edge triples and batches. Keep IDs and cuts deterministic."""
    if n < 2 or queries < 1 or batches < 1:
        raise ValueError("Need at least two vertices, one query and one batch")
    edges = _edges(case, n, Random(seed))
    rng = Random(seed + 1)
    packets = [[_query(case, n, rng) for _ in range(queries)] for _ in range(batches)]
    return edges, packets

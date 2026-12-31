"""Compare the batch engine with an independent search per pair."""

import os
import sys
from itertools import product
from random import Random

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from candidate import _bfs, solve


def reference(graph, s, t):
    reached = {s}
    stack = [s]
    while stack:
        u = stack.pop()
        if u == t:
            return True
        for v in graph[u]:
            if v not in reached:
                reached.add(v)
                stack.append(v)
    return False


def check(graph, pairs, expected=None):
    if expected is None:
        expected = tuple(reference(graph, s, t) for s, t in pairs)
    result = solve(graph, pairs)
    assert type(result) is tuple and len(result) == len(pairs)
    assert all(type(value) is bool for value in result)
    assert result == expected


def boundaries():
    check((), ())
    check(((),), ((0, 0),), (True,))
    check(((0, 0),), ())
    check(((),) * 5, ((1, 4), (4, 4)), (False, True))
    graph = ((1, 1, 0), (2,), (0, 3), (3,), (), (4,), (5, 6))
    pairs = ((2, 0), (2, 3), (3, 0), (4, 4), (5, 3), (6, 4), (0, 6), (2, 3))
    expected = (True, True, False, True, False, True, False, True)
    check(graph, pairs, expected)
    assert _bfs(graph, pairs, reverse=True) == expected
    check(graph, ((2, 3), (2, 6)) * 8192, (True, False) * 8192)
    check(graph, ((0, 3),) * 16384, (True,) * 16384)
    check(graph, ((1, 6),) * 180, (False,) * 180)
    check(graph, ((1, 2),), (True,))
    check(graph, ((4, 5),), (False,))

    # Exercise large target masks and a dense component with loops.
    dense = (tuple(range(97)),) * 97
    check(dense, tuple((u, (u + 2) % 97) for u in range(97)))
    parity = tuple((i + 2,) for i in range(128)) + ((), ())
    check(parity, tuple(product((0, 1, 63, 64, 127), range(130))))
    chain = tuple((i + 1,) for i in range(2048)) + ((),)
    check(chain, ((0, 2048), (1, 0), (1024, 2048), (1050, 3), (2048, 2048)))

    # Disjoint pairs keep the reference cheap across a split and a BFS fallback.
    n = 8194
    graph = tuple((u ^ 1,) for u in range(n))
    pairs = tuple((u, (u + 1) % n) for u in range(n))
    check(graph, pairs)
    check(graph, pairs[:-1] + ((n - 1, 1),))
    check(graph, tuple((i % 3, i) for i in range(n)))


def exhaustive():
    pairs = tuple(product(range(3), repeat=2))
    for mask in range(1 << 9):
        graph = tuple(tuple(v for v in range(3) if mask >> (3 * u + v) & 1)
                      for u in range(3))
        check(graph, pairs)


def generated():
    for seed in range(256):
        rng = Random(seed)
        n = rng.randrange(1, 18)
        width = rng.choice((2, 4, n + 1, 2 * n + 1))
        graph = tuple(tuple(rng.randrange(n) for _ in range(rng.randrange(width)))
                      for _ in range(n))
        if seed % 4 == 0:
            pairs = list(product(range(n), repeat=2))
        else:
            starts = min(n, 2) if seed % 4 == 1 else n
            ends = 1 if seed % 4 == 2 else n
            pairs = [(rng.randrange(starts), rng.randrange(ends)) for _ in range(30)]
        rng.shuffle(pairs)
        check(graph, tuple(pairs + pairs[:3]))


if __name__ == "__main__":
    boundaries()
    exhaustive()
    generated()

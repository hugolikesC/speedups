"""Deterministic differential checks for directed reachability."""

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def reference(graph, requests):
    # Warshall closure, allowing one additional intermediate at each step.
    reach = [{i, *edges} for i, edges in enumerate(graph)]
    for i, suffix in enumerate(reach):
        for row in reach:
            if i in row:
                row.update(suffix)
    return tuple(t in reach[s] for s, t in requests)


def check(graph, pairs, expected=None):
    if expected is None:
        expected = reference(graph, pairs)
    actual = solve(graph, pairs)
    assert type(actual) is tuple and len(actual) == len(pairs)
    assert all(type(value) is bool for value in actual)
    assert actual == expected


def boundaries():
    check((), (), ())
    check(((),), (), ())
    check(((),), ((0, 0),), (True,))
    check(((0, 0), ()), ((0, 1), (1, 0), (0, 0)), (False, False, True))
    graph = ((1, 1), (2,), (0, 3, 3), (3,), (), (4, 5), (5,), ())
    pairs = ((0, 0), (0, 3), (3, 1), (1, 4), (5, 4), (4, 5),
             (6, 4), (7, 7), (1, 0), (0, 3), (2, 1))
    check(graph, pairs, (True, True, False, False, True, False,
                         True, True, True, True, True))
    check(graph, tuple((i, 3) for i in range(8)))
    check(graph, ((5, 0),) * 16384, (False,) * 16384)

    # Parallel arcs must not complete the group before finding its other targets.
    graph = ((1,) * 10 + (2,), (), (3,), (4,), (), ())
    check(graph, ((0, 1), (0, 3), (0, 4), (0, 5), (0, 1)),
          (True, True, True, False, True))


def many_groups():
    # Cycle chain with duplicate arcs. Exercise both search orientations.
    n = 48
    edges = []
    for i in range(0, n, 3):
        onward = (i + 3, i + 3) if i + 3 < n else ()
        edges.extend(((i + 1,), (i + 2,), (i, i + 2) + onward))
    graph = tuple(edges)
    check(graph, tuple((i, j) for i in range(n) for j in range(n)))
    check(graph, tuple((i, j) for j in range(22, 44) for i in range(n)))

    # A deep chain crosses a mask block boundary without recursive calls.
    n = 1537
    chain = tuple((i + 1,) for i in range(n - 1)) + ((),)
    pairs = [(i, (i + n // 2) % n) for i in range(n)]
    random.Random(7).shuffle(pairs)
    pairs = tuple(pairs)
    check(chain, pairs, tuple(s <= t for s, t in pairs))
    check(chain, ((0, n - 1),) * 4097, (True,) * 4097)


def differential():
    for seed in range(320):
        rng = random.Random(seed)
        n = rng.randrange(1, 33)
        edges = []
        for i in range(n):
            choices = n if seed % 4 else i + 1
            edges.append(tuple(rng.randrange(choices)
                               for _ in range(rng.randrange(2 + seed % 11))))
        graph = tuple(edges)
        count = rng.randrange(1 + 5 * n)
        fixed = rng.randrange(n)
        if seed % 5 == 0:
            pairs = tuple((fixed, rng.randrange(n)) for _ in range(count))
        elif seed % 5 == 1:
            pairs = tuple((rng.randrange(n), fixed) for _ in range(count))
        elif seed % 5 == 2:
            pairs = tuple((s, t) for s in range(n) for t in range(n))
        else:
            pairs = tuple((rng.randrange(n), rng.randrange(n)) for _ in range(count))
        check(graph, pairs + pairs[:5])


if __name__ == "__main__":
    boundaries()
    many_groups()
    differential()
    print("Passed boundary cases and 320 seeded graphs.")

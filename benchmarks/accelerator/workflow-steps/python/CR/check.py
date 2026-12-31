"""Literal differential checks and exact long-walk identities."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        x = start
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        answers.append((x, total))
    return tuple(answers)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for i, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (queries[i], pair, expected[i], nxt[:45], cost[:45])


def small_cases():
    rng = Random(46027)
    for trial in range(448):
        n = rng.randrange(1, 47)
        mode = trial % 7
        if mode == 0:
            graph = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            graph = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 2:
            graph = [0] + [rng.randrange(i) for i in range(1, n)]
        elif mode == 3:
            graph = [max(0, i - 1) for i in range(n)]
        elif mode == 4:
            graph = [i ^ 1 if (i ^ 1) < n else i for i in range(n)]
        elif mode == 5:
            graph = list(range(n))
        else:
            # A long shared stem with leaves at several depths.
            split = max(1, n * 2 // 3)
            graph = [max(0, i - 1) for i in range(split)]
            graph.extend(rng.randrange(split) for _ in range(n - split))

        labels = list(range(n))
        rng.shuffle(labels)
        targets = [0] * n
        for i, successor in enumerate(graph):
            targets[labels[i]] = labels[successor]
        nxt = tuple(targets)
        cost = tuple(rng.choice((-1000000, -3, 0, 1000000, rng.randint(-99, 99)))
                     for _ in range(n))
        queries = [(rng.randrange(n), rng.randrange(80)) for _ in range(rng.randrange(36))]
        if trial % 29 == 0:
            queries.clear()
        else:
            if mode in (3, 6):
                # Discover the shared path from the cycle outward.
                queries[:0] = [(v, n + 12) for v in labels]
                queries.extend((v, 7) for v in reversed(labels))
            queries.extend(((labels[0], 0), (labels[-1], 1), (labels[0], 2 * n + 7)))
            queries.extend(queries[:3])
        verify(nxt, cost, tuple(queries))
        verify(nxt, cost, ((labels[0], trial % 83),))


def branch_cases():
    # Discover many two-state extensions on a shared spine. Earlier and
    # later branches overlap in depth but must keep distinct ancestors.
    graph = [1, 2, 0]
    starts = [0]
    for parent in (2, 17, 9, 29, 11):
        for _ in range(17):
            first = len(graph)
            graph.extend((parent, first))
            parent = first + 1
            starts.append(parent)
    queries = [(start, 190) for start in starts]
    queries.extend((start, k) for start in reversed(starts) for k in (6, 12, 21, 30, 6))
    cost = tuple(2 * i - 65 for i in range(len(graph)))
    verify(tuple(graph), cost, tuple(queries))


def all_four_state_graphs():
    cost = (1000000, -8, -1000000, 8)
    for nxt in product(range(4), repeat=4):
        for starts in ((0, 1, 2, 3), (3, 2, 1, 0)):
            queries = tuple((x, k) for x in starts for k in (6, 7, 8, 9, 0, 3))
            verify(nxt, cost, queries)


def rotated_cycles(limit):
    # Seven ring states, then several tails entering at different phases.
    nxt = (1, 2, 3, 4, 5, 6, 0, 4, 7, 8, 1, 10, 11, 7, 13)
    entry = (0, 1, 2, 3, 4, 5, 6, 4, 4, 4, 1, 1, 1, 4, 4)
    depth = (0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 1, 2, 3, 2, 3)
    potential = tuple((i - 6) ** 3 * 300 for i in range(len(nxt)))
    queries = tuple((x, limit - offset) for x in (3, 9, 7, 14, 13, 11, 12, *range(15))
                    for offset in range(8))
    for drift in (0, -250000, 500000):
        # Differences of potential cancel at every intermediate vertex.
        cost = tuple(drift + potential[y] - potential[x] for x, y in enumerate(nxt))
        expected = []
        for x, k in queries:
            end = (entry[x] + k - depth[x]) % 7
            expected.append((end, drift * k + potential[end] - potential[x]))
        verify(nxt, cost, queries, tuple(expected))
        # A lone request uses the checkpoint walk instead of the index.
        single = queries.index((14, limit))
        verify(nxt, cost, (queries[single],), (expected[single],))


def islands(limit):
    # A row of disconnected rings. Every edge pays a constant plus
    # the signed change of local index, including the wrap to zero.
    nxt, cost, queries, expected = [], [], [], []
    for period in range(1, 24):
        base = len(nxt)
        rate = (period - 12) * 10000
        for i in range(period):
            successor = (i + 1) % period
            nxt.append(base + successor)
            cost.append(rate + successor - i)
        for i in reversed(range(period)):
            for steps in (limit, limit - period, period + 1):
                end = base + (i + steps) % period
                queries.append((base + i, steps))
                expected.append((end, rate * steps + end - base - i))
    verify(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))


def long_tail(limit):
    length = 2401
    nxt = tuple(range(1, length + 5)) + (length,)
    cost = tuple(2 * i - 3 for i in range(length)) + (-7,) * 5
    # Start at the cycle, then add the tail one state at a time.
    queries = [(x, limit) for x in range(length + 4, -1, -1)]
    for x in (0, 2, 101, 1703, length - 2):
        remaining = length - x
        for k in (0, 1, 29, 151, 2011, remaining - 1, remaining,
                  remaining + 1, limit - 7, limit, 29):
            queries.append((x, k))
    expected = []
    for x, k in queries:
        count = min(k, max(0, length - x))
        total = count * (2 * x + count - 4) - 7 * (k - count)
        end = x + k if x + k < length else length + (x + k - length) % 5
        expected.append((end, total))
    verify(nxt, cost, tuple(queries), tuple(expected))
    # The same tail should also work as one uninterrupted run.
    head = queries.index((0, limit))
    verify(nxt, cost, (queries[head], *reversed(queries)), (expected[head], *reversed(expected)))
    verify(nxt, cost, (queries[head],), (expected[head],))
    # Sparse requests stop within the tail, just at a checkpoint or
    # after seeing the five-state cycle. Compare directly at these sizes.
    verify(nxt, cost, ((0, 160), (750, 128), (length - 100, 258), (length, 75)))


def main():
    small_cases()
    all_four_state_graphs()
    branch_cases()
    limit = 10**15
    verify((0,), (-1000000,), ((0, limit), (0, 0), (0, limit)),
           ((0, -(10**21)), (0, 0), (0, -(10**21))))
    rotated_cycles(limit)
    islands(limit)
    long_tail(limit)


if __name__ == "__main__":
    main()

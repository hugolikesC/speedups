"""Literal small walks and independent exact formulas for very long walks."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


def literal(nxt, cost, queries):
    out = []
    for start, steps in queries:
        x, total = start, 0
        while steps:
            total, x = total + cost[x], nxt[x]
            steps -= 1
        out.append((x, total))
    return tuple(out)


def check(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries)
    for i, answer in enumerate(got):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is int and type(answer[1]) is int
        assert answer == expected[i], (len(nxt), i, queries[i], answer, expected[i])


def small_graphs():
    # Every labelled successor map up to four states.
    for n in range(1, 5):
        cost = tuple(11 * i - 17 for i in range(n))
        queries = tuple((x, k) for k in (9, 0, 21, 8, 1, 2, 12) for x in range(n))
        for nxt in product(range(n), repeat=n):
            check(nxt, cost, queries)

    rng = Random(3185609)
    for trial in range(480):
        n = rng.randrange(1, 41)
        kind = trial % 6
        if kind == 0:
            edges = [rng.randrange(n) for _ in range(n)]
        elif kind == 1:
            edges = list(range(n))
            rng.shuffle(edges)
        elif kind == 2:
            edges = [rng.randrange(i + 1) for i in range(n)]
        elif kind == 3:
            edges = list(range(1, n)) + [rng.randrange(n)]
        elif kind == 4:
            edges = [i // 2 for i in range(n)]
        else:
            edges = [max(0, i - 1) if i % 5 else i for i in range(n)]
        # Relabel the graph so index order carries no traversal information.
        labels = list(range(n))
        rng.shuffle(labels)
        nxt = [0] * n
        for i, parent in enumerate(edges):
            nxt[labels[i]] = labels[parent]
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        fixed = rng.randrange(n)
        queries = [
            (fixed if trial % 7 == 0 else rng.randrange(n), rng.randrange(4 * n + 12))
            for _ in range(rng.randrange(25))
        ]
        if queries:
            queries.extend(((fixed, 0), (fixed, 1), queries[0], queries[-1]))
        check(tuple(nxt), cost, tuple(queries))

    # Several sparse starts, some finishing before the first repeat.
    nxt = tuple(range(1, 600)) + (590,)
    cost = tuple(i - 300 for i in range(600))
    check(nxt, cost, ((31, 103), (45, 67), (590, 93), (31, 75), (31, 103)))
    # The short orbit at 590 resolves before a longer tail forces a
    # shared traversal. The latter also passes through state 590.
    check(nxt, cost, ((1, 101), (1, 93), (11, 73), (590, 901), (590, 651)))
    # The final group has a shorter maximum stored behind its latest request.
    check(nxt, cost, ((1, 108), (590, 1103), (1, 77), (590, 883), (1, 71)))
    check(nxt, cost, ())
    # Two groups have periods exactly equal to the exploratory budget.
    nxt = tuple(x + 1 if (x + 1) % 16 else x - 15 for x in range(256))
    check(nxt, cost[:256], ((37, 111), (129, 145), (129, 113)))


def long_chain():
    tail = 3203
    ring = (-1000000, 16, -6, 39, 7, -4, 0)
    nxt = tuple(range(1, tail + len(ring))) + (tail,)
    cost = tuple(2 * x - tail for x in range(tail)) + ring

    def answer(start, steps):
        # The chain charges an arithmetic progression of common difference 2.
        count = min(steps, max(0, tail - start))
        total = count * (2 * start - tail + count - 1)
        x = start + count
        if steps == count:
            return x, total
        offset = x - tail
        turns, extra = divmod(steps - count, len(ring))
        rotated = ring[offset:] + ring[:offset]
        total += turns * sum(ring) + sum(rotated[:extra])
        return tail + (offset + extra) % len(ring), total

    horizons = (10**15, tail - 1, 0, tail + 1, 99, tail, 10**15 - 9, tail + 7, 10**15)
    for starts in ((0,), (tail + 3, 22, tail - 1, 0, tail, 1111)):
        queries = tuple((x, k) for k in horizons for x in starts)
        check(nxt, cost, queries, tuple(answer(*q) for q in queries))


def converging_paths():
    # Repeated halving gives x, floor(x/2), ... with infinite sum
    # 2*x - popcount(x). Subtract the sum starting at the endpoint.
    nxt = tuple(i // 2 for i in range(4096))
    cost = tuple(i - 1000000 for i in range(4096))
    queries = tuple(
        (start, steps)
        for start in range(4095, -1, -13)
        for steps in (10**15, 9, 10, 12, 11, 0, 10**15 - 1)
    )
    expected = []
    for x, k in queries:
        end = x >> min(k, x.bit_length())
        series = 2 * (x - end) - x.bit_count() + end.bit_count()
        expected.append((end, series - 1000000 * k))
    check(nxt, cost, queries, tuple(expected))


def independent_cycles():
    # Five interleaved rings, each with its own fixed charge.
    nxt = tuple((x + 5) % 30 for x in range(30))
    cost = (-1000000, 1000000, 0, -1, 7) * 6
    queries = tuple((x, k) for x in range(30) for k in (10**15, 10**15 - 1, 12, 13, 0))
    expected = tuple(((x + 5 * k) % 30, cost[x] * k) for x, k in queries)
    check(nxt, cost, queries, expected)

    loops = (0, 1, 2)
    charges = (-1000000, 0, 1000000)
    queries = ((2, 10**15), (0, 10**15), (2, 10**15), (1, 10**15), (0, 0))
    check(loops, charges, queries, tuple((x, charges[x] * k) for x, k in queries))

    # A nonconstant zero-sum cycle. Every intermediate potential cancels.
    nxt = tuple(range(1, 41)) + (0,)
    level = tuple(x * (31 - x) for x in range(41))
    cost = tuple(level[y] - level[x] for x, y in enumerate(nxt))
    queries = tuple((x, k) for x in range(41) for k in (10**15, 82, 40, 11, 9))
    expected = []
    for x, k in queries:
        y = (x + k) % 41
        expected.append((y, level[y] - level[x]))
    check(nxt, cost, queries, tuple(expected))


if __name__ == "__main__":
    small_graphs()
    long_chain()
    converging_paths()
    independent_cycles()

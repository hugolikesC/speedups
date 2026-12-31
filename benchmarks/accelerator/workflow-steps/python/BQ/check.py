"""Compare literal walks and independently counted orbits."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    assert sum(k for _, k in queries) < 100_000
    legs = tuple(zip(nxt, cost))
    result = []
    for point, remaining in queries:
        total = 0
        while remaining:
            point, delta = legs[point]
            total += delta
            remaining -= 1
        result.append((point, total))
    return tuple(result)


def compare(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries)
    for query, got, want in zip(queries, result, expected):
        assert type(got) is tuple and all(type(x) is int for x in got)
        assert got == want, (query, got, want)
    assert result == expected


def small_graphs():
    for n in range(1, 5):
        queries = tuple((s, k) for s in range(n - 1, -1, -1)
                        for k in (12, 0, 1, 2, 7, 8, 9, 13, 21))
        for nxt in product(range(n), repeat=n):
            compare(nxt, (17, -13, 2, -11)[:n], queries)


def composed(nxt, cost, queries):
    # Independently compose two identical jumps at a time. Retain
    # only the current power, and apply it to queries that need it.
    at = [s for s, k in queries]
    totals = [0] * len(at)
    bit = 1
    largest = max(k for _, k in queries)
    while bit <= largest:
        for i, (_, steps) in enumerate(queries):
            if steps & bit:
                totals[i] += cost[at[i]]
                at[i] = nxt[at[i]]
        cost = tuple(v + cost[nxt[i]] for i, v in enumerate(cost))
        nxt = tuple(nxt[s] for s in nxt)
        bit *= 2
    return tuple(zip(at, totals))


def mixed_horizons(h):
    rng = Random(901285)
    for size in (31, 65, 151):
        for _ in range(5):
            # A long chain enters the middle of a ring. Random spurs
            # join every part of the chain, including the ring itself.
            chain = size // 2
            nxt = (1, 2, 3, 4, 0, 3) + tuple(range(5, chain - 1))
            nxt += tuple(rng.randrange(i) for i in range(chain, size))
            cost = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(size))
            head = tuple((s, h - s) for s in range(chain))
            middle = tuple((s, rng.randint(9, size)) for s in reversed(range(size)))
            tail = tuple((s, rng.randrange(h + 1)) for s in range(size))
            queries = head + middle + tail + middle[:12]
            compare(nxt, cost, queries, composed(nxt, cost, queries))


def random_graphs():
    rng = Random(434249)
    for test in range(480):
        n = rng.randint(1, 58)
        kind = test % 6
        if kind == 0:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        elif kind == 1:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        elif kind == 2:
            nxt = tuple(max(0, x - 1) for x in range(n))
        elif kind == 3:
            perm = list(range(n))
            rng.shuffle(perm)
            nxt = tuple(perm)
        elif kind == 4:
            nxt = tuple(rng.randrange(x + 1) for x in range(n))
        else:
            nxt = tuple(x if x < 3 else rng.randrange(3) for x in range(n))
        cost = tuple(rng.choice((0, -1_000_000, 1_000_000, rng.randint(-25, 25)))
                     for _ in range(n))
        queries = [(rng.randrange(n), rng.randrange(103)) for _ in range(rng.randrange(28))]
        if kind == 2:
            queries[:0] = [(x, 9) for x in range(n)]
        if test % 11 == 0:
            queries = [(0, 0), (n - 1, 1), (0, 0), (n - 1, 8), (n - 1, 9)]
        elif test % 13 == 0:
            queries = []
        elif queries:
            queries.append(queries[0])
        compare(nxt, cost, tuple(queries))
        compare(nxt, cost, ((rng.randrange(n), rng.randint(9, 210)),))


def branched_tails():
    # Record the main tail in one walk. Then discover each side branch
    # one point at a time, including siblings with the same parent.
    nxt = [0] + list(range(48))
    queries = [(48, 32), (0, 86)]
    for parent in (32, 15, 7, 32, 47, 2, 21):
        for _ in range(18):
            nxt.append(parent)
            parent = len(nxt) - 1
            queries.extend(((parent, 10), (parent, 19), (parent, 27)))
    cost = tuple(i * i - 1003 for i in range(len(nxt)))
    compare(tuple(nxt), cost, tuple(queries + queries[50:80]))
    compare(tuple(nxt), cost, tuple(reversed(queries)))


def long_tail(h):
    # State s drops to zero in s steps and then remains there. Increasing
    # starts split a long tail into singletons for the ancestor pass.
    n = 2417
    nxt = (0,) + tuple(range(n - 1))
    cost = tuple(i - 1000 for i in range(n))
    queries = [(s, 9) for s in range(n)]
    queries.extend((s, k) for s in (n - 1, 17, 0, 2071, 1)
                   for k in (0, 1, max(s - 1, 0), s, s + 1, h - 1, h))
    queries.append((n - 1, h))
    answers = []
    for start, k in queries:
        moved = min(start, k)
        descending = moved * (2 * start - moved + 1) // 2
        answers.append((start - moved, descending - 1000 * k))
    compare(nxt, cost, tuple(queries), tuple(answers))
    compare(nxt, cost, ((n - 1, h),), (answers[-1],))
    compare(nxt, cost, ((n - 1, 75), (64, 116)))


def cycle(h):
    cost = (-1_000_000, 13, -8, -1, 17, -5, 2)
    nxt = (1, 2, 3, 4, 5, 6, 0)
    queries = tuple((s, k) for s in range(7) for k in (h, 7, 0, h - 1, 13, h - 17))
    expected = []
    for s, k in queries:
        whole, rest = divmod(k, 7)
        partial = sum((cost + cost)[s:s + rest])
        expected.append(((s + rest) % 7, whole * sum(cost) + partial))
    compare(nxt, cost, queries, tuple(expected))
    compare(nxt, cost, (queries[0],), (expected[0],))


def zero_lap(h):
    # Tail records give the exact leg count, cost and first cycle state.
    # Each complete traversal of the three-state circuit adds zero.
    nxt = (1, 2, 0, 2, 3, 3, 0, 6, 6)
    cost = (-9, 4, 5, 7, -8, 11, 9, -4, 5)
    tails = ((0, 0, 0), (0, 0, 1), (0, 0, 2), (1, 7, 2),
             (2, -1, 2), (2, 18, 2), (1, 9, 0), (2, 5, 0), (2, 14, 0))
    partial = ((0, -9, -5), (0, 4, 9), (0, 5, -4))
    for order in (range(9), (5, 7, 6, 8, 4, 3, 1, 0, 2)):
        queries = tuple((s, k) for s in order for k in (h, h - 1, h - 2))
        expected = []
        for s, k in queries:
            length, fee, entry = tails[s]
            extra = (k - length) % 3
            expected.append(((entry + extra) % 3, fee + partial[entry][extra]))
        compare(nxt, cost, queries, tuple(expected))


if __name__ == "__main__":
    small_graphs()
    random_graphs()
    branched_tails()
    horizon = 10**15
    mixed_horizons(horizon)
    long_tail(horizon)
    cycle(horizon)
    zero_lap(horizon)
    compare((0,), (1_000_000,), ((0, horizon), (0, 0)), ((0, 10**21), (0, 0)))
    print("All graphs through four states, 480 random batches and single walks passed")
    print("Branch tests, 15 mixed-horizon checks and four large families passed")

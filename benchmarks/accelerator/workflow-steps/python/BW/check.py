"""Check exact walks literally on small inputs and analytically on long ones."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


def literal(nxt, cost, queries):
    results = []
    for x, steps in queries:
        balance = 0
        while steps:
            balance += cost[x]
            x = nxt[x]
            steps -= 1
        results.append((x, balance))
    return tuple(results)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    answer = solve(nxt, cost, queries)
    assert type(answer) is tuple and len(answer) == len(queries)
    for query, got, want in zip(queries, answer, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is type(got[1]) is int
        assert got == want, (len(nxt), query, got, want)
    assert answer == expected


def random_checks():
    rng = Random(46076)
    for case in range(480):
        n = rng.randrange(1, 46)
        mode = case % 8
        if mode == 0:
            raw = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            raw = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 2:
            raw = [rng.randrange(i + 1) for i in range(n)]
        elif mode == 3:
            raw = [i // 2 for i in range(n)]
        elif mode == 4:
            raw = list(range(n))
        elif mode == 5:
            raw = [min(i ^ 1, n - 1) for i in range(n)]
        elif mode == 6:
            raw = []
            while len(raw) < n:
                first = len(raw)
                end = min(n, first + rng.randrange(1, 8))
                raw.extend(range(first + 1, end))
                raw.append(first)
        else:
            raw = [0] + list(range(n - 1))
        labels = list(range(n))
        rng.shuffle(labels)
        nxt = [0] * n
        for i, j in enumerate(raw):
            nxt[labels[i]] = labels[j]
        nxt = tuple(nxt)
        cost = tuple(rng.randrange(-1000000, 1000001) for _ in nxt)
        if case % 19 == 0:
            cost = (0,) * n
        count = rng.randrange(30)
        requests = [(rng.randrange(n), rng.randrange(100)) for _ in range(count)]
        if count >= 4:
            requests[0] = (labels[0], 0)
            requests[1] = (labels[-1], 1)
            requests[-1] = requests[2]
        verify(nxt, cost, tuple(requests))
        verify(nxt, cost, ((labels[0], 74 + rng.randrange(55)),))


def branching_checks():
    # Several successive short additions enter the cycle late. Some
    # endpoints still lie in the tails despite positive coordinates.
    nxt = list(range(1, 37)) + [0]
    for i in range(37, 100):
        nxt.append(i - 1)
    for join in (88, 88, 53, 37, 35, 18):
        first = len(nxt)
        nxt.append(join)
        nxt.extend(range(first, first + 15))
    nxt = tuple(nxt)
    cost = tuple(3 * i - 215 for i in range(len(nxt)))
    requests = [(0, 113)]
    requests.extend((i, 101) for i in range(37, 100))
    requests.extend((i, 47) for i in range(115, len(nxt), 16))
    for i in (55, 98, 102, 115, 125, 131, 147, 159, 177, 195):
        requests.extend((i, length) for length in range(0, 136))
    verify(nxt, cost, tuple(requests))
    verify(nxt, cost, tuple(reversed(requests)))


def cutoff_checks():
    # Cross the sparse lookup threshold with the same 16 walk lengths.
    for n in (2048, 2049):
        nxt = tuple(range(1, n)) + (n - 6,)
        cost = tuple(500000 - 421 * i for i in range(n))
        lengths = (0, 1, 2, 9, 10, 63, 64, 65, 255, 256, 257, 258, 37, 501, 17, 900)
        queries = tuple((i * 127, k) for i, k in enumerate(lengths))
        verify(nxt, cost, queries)
        verify(nxt, cost, tuple(reversed(queries)))

        # Very little work can hide inside a large mostly empty batch.
        short = ((1, 0), (5, 1), (17, 2)) * 40
        verify(nxt, cost, short + ((0, n // 8),) + short)
        verify(nxt, cost, short + ((0, n // 8 + 1),) + short)
        verify(nxt, cost, short + ((1, 333), (0, 275)))


def huge_checks():
    huge = 10**15
    verify((0,), (-1000000,), ((0, huge), (0, 0), (0, huge)),
           ((0, -1000000 * huge), (0, 0), (0, -1000000 * huge)))
    verify((1, 0), (1000000, -999999), ((0, huge), (1, huge - 1), (1, 2)),
           ((0, huge // 2), (0, (huge - 1) // 2 - 999999), (1, 1)))

    # The tail has an arithmetic progression of costs and the last
    # state always charges the same amount. Cover the boundary exactly.
    length = 4103
    nxt = tuple(range(1, length + 1)) + (length,)
    cost = tuple(2 * i - 5000 for i in range(length)) + (-999983,)
    requests = ((0, huge), (17, huge - 99), (0, length), (0, length - 1),
                (1, length), (length, huge), (length - 1, huge), (0, huge))
    expected = []
    for start, steps in requests:
        take = min(steps, length - start)
        tail = take * (2 * start + take - 1 - 5000)
        expected.append((start + take, tail - (steps - take) * 999983))
    verify(nxt, cost, requests, tuple(expected))
    verify(nxt, cost, requests[:1], tuple(expected[:1]))

    # Complete turns cost -9. Charge the remaining consecutive entries
    # using a doubled seven-element sequence.
    nxt = (1, 2, 3, 4, 5, 6, 0)
    cost = (6, -25, 9, 5, 11, -7, -8)
    requests = tuple((i, huge - j) for i in range(7) for j in range(8))
    expected = []
    for start, steps in requests:
        turns, rest = divmod(steps, 7)
        last = sum((cost + cost)[start:start + rest])
        expected.append(((start + rest) % 7, -9 * turns + last))
    verify(nxt, cost, requests, tuple(expected))
    verify(nxt, cost, requests[-2:], tuple(expected[-2:]))

    # The second component has two distinct cycle entries and several
    # paths merging before those entries. Eight steps reach either cycle.
    nxt = (1, 2, 0, 4, 5, 6, 3, 5, 7, 8, 9, 6, 11, 8, 13)
    cost = (8, -13, 4, -999981, -1000000, -999999, -800001,
            14, -33, 6, 0, 11, -17, -9, 7)
    requests = tuple((i, huge - j) for i in range(len(nxt)) for j in (0, 3, 13))
    expected = []
    for start, steps in requests:
        cycle = cost[:3] if start < 3 else cost[3:7]
        turns, rest = divmod(steps - 8, len(cycle))
        end, value = literal(nxt, cost, ((start, 8 + rest),))[0]
        expected.append((end, value + turns * sum(cycle)))
    verify(nxt, cost, requests, tuple(expected))

    # Discover the chain in reverse, one state per path. A recursive
    # reverse traversal would exceed the usual recursion depth.
    n = 3073
    nxt = (0,) + tuple(range(n - 1))
    cost = tuple(range(n))
    requests = tuple((i, 128) for i in range(n))
    requests += ((3072, 40), (3072, 40), (3072, 2500), (3072, huge), (2500, huge))
    expected = []
    for start, steps in requests:
        end = max(0, start - steps)
        expected.append((end, (start - end) * (start + end + 1) // 2))
    verify(nxt, cost, requests, tuple(expected))


if __name__ == "__main__":
    random_checks()
    branching_checks()
    cutoff_checks()
    huge_checks()

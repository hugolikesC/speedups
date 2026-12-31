"""Small literal and large analytic checks for deterministic walks."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve

HUGE = 10**15


def literal(nxt, cost, queries):
    replies = []
    for x, count in queries:
        total = 0
        for _ in range(count):
            total += cost[x]
            x = nxt[x]
        replies.append((x, total))
    return tuple(replies)


def check(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries)
    for i, pair in enumerate(got):
        assert type(pair) is tuple and len(pair) == 2
        assert all(type(value) is int for value in pair)
        assert pair == expected[i], (i, queries[i], pair, expected[i])


def random_checks():
    rng = Random(78132)
    for trial in range(512):
        n = rng.randint(1, 48)
        mode = trial % 8
        if mode == 0:
            links = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            links = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 2:
            links = [i // 2 for i in range(n)]
        elif mode == 3:
            links = [rng.randrange(n)] * n
        elif mode == 4:
            # Disjoint cycles including fixed points.
            links = list(range(n))
            rng.shuffle(links)
        elif mode == 5:
            links = [i - 1 if i % 5 else i for i in range(n)]
        elif mode == 6:
            links = [rng.randrange(min(n, 4)) for _ in range(n)]
        else:
            links = list(range(1, n)) + [0]
        # Randomly relabel every topology, including the cycle and long tails.
        perm = list(range(n))
        rng.shuffle(perm)
        targets = [0] * n
        for i, j in enumerate(links):
            targets[perm[i]] = perm[j]
        weights = tuple(rng.choice((-1000000, 1000000, -3, 0, 2, rng.randint(-36, 36)))
                        for _ in range(n))
        q = rng.randrange(35)
        queries = [(rng.randrange(n), rng.randrange(110)) for _ in range(q)]
        if q > 5:
            queries[1] = queries[-1]
            queries[2] = (queries[0][0], 0)
            queries[3] = (queries[0][0], 8)
            queries[4] = (queries[0][0], 9)
        check(tuple(targets), weights, tuple(queries))


def tiny_graphs():
    for n in range(1, 5):
        queries = tuple((i, k) for i in range(n) for k in (0, 1, 2, 8, 9, 10, 15, 19, 22))
        for links in product(range(n), repeat=n):
            check(links, (-1000000, 17, 0, 1000000)[:n], queries)


def orbit_boundaries():
    # Open frontier, extension, end of a lap, and starts inside prior paths.
    nxt = tuple(range(1, 400)) + (280,)
    cost = tuple(i - 201 for i in range(400))
    check(nxt, cost, ((0, 9), (9, 21), (2, 13), (5, 25), (4, 395), (399, 11),
                      (291, 109), (0, 400), (1, 400), (399, 240), (1, 400)))
    # A second start outside the discovered path forces a switch after a
    # substantial prefix. Later requests include the first component again.
    nxt = nxt[:319] + (0,) + nxt[320:399] + (320,)
    check(nxt, cost, ((0, 515), (210, 333), (350, 500), (0, 515), (335, 9)))
    check((0,), (17,), ())
    check((1, 2, 2, 4, 3), (11, -5, 3, 6, -6),
          ((0, 2), (1, 1), (0, 9), (2, 8), (3, 5), (4, 4), (0, 0)))


def large_cycles():
    check((0,), (-1000000,), ((0, HUGE), (0, 0), (0, HUGE)),
          ((0, -1000000 * HUGE), (0, 0), (0, -1000000 * HUGE)))
    check((1, 0), (1000000, -999999), ((0, HUGE), (1, HUGE-1)),
          ((0, HUGE // 2), (0, HUGE // 2 - 1 - 999999)))
    # Three-state cycle with zero net charge, plus a disjoint constant-cost ring.
    nxt = (1, 2, 0, 4, 5, 6, 7, 3)
    cost = (7, -12, 5, 1000000, 1000000, 1000000, 1000000, 1000000)
    queries = ((0, HUGE), (3, HUGE), (2, HUGE), (4, HUGE-1),
               (1, HUGE-2), (0, HUGE), (5, HUGE-12))
    check(nxt, cost, queries, ((1, 7), (3, HUGE * 1000000), (0, 5),
                               (3, (HUGE-1) * 1000000), (0, -7),
                               (1, 7), (3, (HUGE-12) * 1000000)))


def long_tail():
    t = 4097
    nxt = tuple(range(1, t + 5)) + (t,)
    ring = (-1000000, 12, -33, 7, 0)
    cost = tuple(2 * i + 1 - t for i in range(t)) + ring

    def known(x, steps):
        # Telescope differences of f(x) = x² - t*x along the tail.
        end = min(t, x + steps)
        total = end * (end - t) - x * (x - t)
        if end == x + steps:
            return end, total
        laps, rest = divmod(x + steps - t, 5)
        return t + rest, total + laps * sum(ring) + sum(ring[:rest])

    boundary = ((0, t-1), (0, t), (0, t+1), (0, t+4), (0, t+5),
                (0, HUGE), (t, HUGE), (t-1, 0), (0, t+5))
    check(nxt, cost, boundary, tuple(known(*q) for q in boundary))
    mixed = boundary + tuple((j, k) for j in range(0, t, 37)
                             for k in (9, t-j, t-j+5, HUGE-j))
    check(nxt, cost, mixed, tuple(known(*q) for q in mixed))


def deep_branches():
    # A separate incoming edge at every point on a long spine.
    n = 2105
    nxt = (0,) + tuple(range(n-1)) + tuple(range(n))
    cost = (-1000000,) + (1000000,) * (n-1) + (-17,) * n
    queries = tuple((n+i, k) for i in range(n) for k in (HUGE, 9, 1+i//2))
    answers = tuple(
        (max(0, i+1-k), -17 + (2*min(i, k-1) + 1 - k) * 1000000)
        for i in range(n) for k in (HUGE, 9, 1+i//2)
    )
    check(nxt, cost, queries, answers)


if __name__ == "__main__":
    random_checks()
    tiny_graphs()
    orbit_boundaries()
    large_cycles()
    long_tail()
    deep_branches()
    print("Verified 512 random graphs, 288 exhaustive tiny graphs and analytic long walks")

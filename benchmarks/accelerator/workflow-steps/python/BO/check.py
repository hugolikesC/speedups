"""Literal and analytic checks of deterministic walks with signed costs."""

from itertools import permutations, product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    results = []
    for start, steps in queries:
        state = start
        total = 0
        while steps:
            total += cost[state]
            state = nxt[state]
            steps -= 1
        results.append((state, total))
    return tuple(results)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(expected) == len(queries)
    for query, result, answer in zip(queries, got, expected):
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is int and type(result[1]) is int
        assert result == answer, (query, result, answer)
    return got


def random_graphs():
    rng = Random(286043)
    for trial in range(448):
        n = rng.randrange(1, 45)
        mode = trial % 8
        if mode == 0:
            edges = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            edges = list(range(n))
            rng.shuffle(edges)
        elif mode == 2:
            edges = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 3:
            edges = [0] + list(range(n - 1))
        elif mode == 4:
            edges = [0] + [rng.randrange(i) for i in range(1, n)]
        elif mode == 5:
            edges = [rng.randrange(n)] * n
        elif mode == 6:
            edges = list(range(n))
        else:
            edges = [(i + 1) % n for i in range(n)]

        # Relabel the vertices while keeping the same connectivity.
        names = list(range(n))
        rng.shuffle(names)
        links = [0] * n
        for i, target in enumerate(edges):
            links[names[i]] = names[target]
        nxt = tuple(links)
        if trial % 3:
            cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        else:
            cost = tuple(rng.choice((-1000000, -1, 0, 1, 1000000)) for _ in range(n))

        batch = [(rng.randrange(n), rng.randrange(4 * n + 7)) for _ in range(14)]
        batch += [(names[0], k) for k in (0, 1, 4, 5, n, n + 1)]
        if mode in (3, 4):
            # Discover nearer branches before their predecessors.
            batch = [(i, 5) for i in names] + batch
        batch.extend((batch[1], batch[0], batch[1]))
        queries = tuple(batch)
        verify(nxt, cost, queries)
        verify(nxt, cost, (queries[0],))
        if trial % 11 == 0:
            verify(nxt, cost, ())


def four_states():
    # Exhaust the possible successor functions, including every placement
    # of fixed points, cycles and mergers among these four signed states.
    cost = (1000000, -13, 0, -1000000)
    queries = tuple((s, k) for k in (7, 0, 1, 4, 5, 6, 8, 13, 32) for s in (3, 1, 2, 0))
    for nxt in product(range(4), repeat=4):
        verify(nxt, cost, queries)
        verify(nxt, cost, ((0, 32),))


def branch_crossings():
    # Several branches enter different interior positions of the same
    # earlier branch. Two components reuse the same stack depths.
    links = list(range(1, 26))
    for last, destination in ((4, 2), (12, 1), (15, 7), (17, 14),
                              (20, 13), (22, 9), (24, 22)):
        links[last] = destination
    # The last two one-step entrances also exercise the cost adjustment
    # when a deferred walk starts outside the already recorded routes.
    nxt = tuple(links) + tuple(i + 25 for i in links) + (16, 41)
    cost = tuple((i - 19) * (i + 2) for i in range(52))
    openings = (0, 5, 13, 16, 18, 21, 23)
    first = tuple((s + offset, 11) for s in openings for offset in (0, 25))
    later = tuple((s, k) for s in range(52) for k in range(21))
    joined = first + later + ((16, 5), (18, 6), (23, 5), (16, 5))
    saved = verify(nxt, cost, joined)
    verify(nxt, cost, joined[::-1])
    # Register every path without deferring any answers. Then request
    # crossings in all orders at two different positions of the same run.
    registered = tuple((s, 64) for s in openings)
    crossings = ((23, 5), (16, 5), (18, 6), (50, 5))
    for sequence in permutations(crossings):
        verify(nxt, cost, registered + sequence)
    assert saved == literal(nxt, cost, joined)


def random_junctions():
    # Force interior junctions on routes of unequal lengths. Vary which
    # descendant issues a deferred request first, keeping discovery fixed.
    rng = Random(94127)
    for _ in range(64):
        links = [1, 2, 3, 4, rng.randrange(5)]
        entrances = [0]
        for i in range(12):
            first = len(links)
            size = rng.randint(2, 7)
            join = rng.randrange(first) if not i else rng.randrange(5, first)
            entrances.append(first)
            links.extend(range(first + 1, first + size))
            links.append(join)
        nxt = tuple(links)
        cost = tuple(rng.randrange(-999, 1000) for _ in nxt)
        opened = tuple((v, len(nxt) + 1) for v in entrances)
        batch = [(rng.randrange(len(nxt)), rng.randint(5, 19)) for _ in range(38)]
        batch.extend((v, 7) for v in entrances)
        rng.shuffle(batch)
        verify(nxt, cost, opened + tuple(batch))
        verify(nxt, cost, opened + tuple(reversed(batch)))


def long_tail():
    length = 3073
    cycle = (1000000, -999999, -700000)
    nxt = tuple(range(1, length + 3)) + (length,)
    cost = tuple(2 * i - length for i in range(length)) + cycle
    huge = 10**15

    def analytic(start, steps):
        count = min(steps, max(0, length - start))
        total = count * (2 * start + count - 1 - length)
        if count == steps:
            return start + count, total
        phase = start + count - length
        turns, extra = divmod(steps - count, 3)
        partial = sum((cycle + cycle)[phase:phase + extra])
        return length + (phase + extra) % 3, total + turns * sum(cycle) + partial

    # Discover more than 3000 tail states in reverse order. Even after
    # skipping single entrances, the branch stack exceeds 1500 levels.
    batch = [(i, 5 if i % 2 else huge) for i in range(length + 2, -1, -1)]
    batch += [(0, k) for k in (0, 5, 6, 2000, length - 1, length, length + 1, huge)]
    batch += [(7, length - 9), (length + 2, huge - 1), (0, 2000)]
    queries = tuple(batch)
    expected = tuple(analytic(*q) for q in queries)
    verify(nxt, cost, queries, expected)
    verify(nxt, cost, queries[::-1], expected[::-1])
    verify(nxt, cost, ((0, huge),), (analytic(0, huge),))


def sparse_crossings():
    # Constant costs make the total independent of how many tail segments
    # a request crosses. The endpoints count down to a fixed point.
    n = 3072
    nxt = (0,) + tuple(range(n - 1))
    cost = (1,) * n
    huge = 10**15
    queries = ((96, huge), (192, huge), (288, huge), (384, huge), (384, 200),
               (384, 114), (1000, 25), (n - 1, huge), (384, 200))
    expected = tuple((max(0, start - k), k) for start, k in queries)
    verify(nxt, cost, queries, expected)


def huge_cycles():
    huge = 10**15
    verify((0,), (-1000000,), ((0, huge),), ((0, -(10**21)),))
    verify((0,), (1000000,), ((0, 0), (0, huge), (0, huge)),
           ((0, 0), (0, 10**21), (0, 10**21)))
    nxt = (1, 2, 3, 0, 5, 4, 6)
    cost = (1000000, -200000, 100000, -900000, -999999, -1000000, 0)
    queries = ((2, huge), (5, huge), (6, huge), (2, huge - 1),
               (4, huge - 1), (0, huge), (5, huge))
    pair_total = -(huge // 2) * 1999999
    expected = ((2, 0), (5, pair_total), (6, 0), (1, 200000),
                (5, pair_total + 1000000), (0, 0), (5, pair_total))
    verify(nxt, cost, queries, expected)
    for query, answer in zip(queries, expected):
        verify(nxt, cost, (query,), (answer,))


if __name__ == "__main__":
    random_graphs()
    four_states()
    branch_crossings()
    random_junctions()
    long_tail()
    sparse_crossings()
    huge_cycles()

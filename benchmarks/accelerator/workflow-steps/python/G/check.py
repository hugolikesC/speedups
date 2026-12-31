"""Differential and analytical checks for weighted deterministic walks."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    results = []
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        results.append((state, total))
    return tuple(results)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries) == len(expected)
    for q, result, answer in zip(queries, actual, expected):
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is int and type(result[1]) is int
        assert result == answer, (len(nxt), q, result, answer)
    return actual


def small():
    # Every map through four states, including disconnected components.
    for n in range(1, 5):
        jobs = tuple((x, t) for x in range(n) for t in (0, 1, 2, 7, 8, 9, 17, 33))
        cost = (-1000000, 1000000, 0, 7)[:n]
        for nxt in product(range(n), repeat=n):
            verify(nxt, cost, jobs)
    verify((0,), (3,), ())
    r = Random(45809)
    for i in range(512):
        n = r.randint(1, 95)
        mode = i % 5
        if mode == 0:
            nxt = tuple(r.randrange(n) for _ in range(n))
        elif mode == 1:
            # Repeated short backward links create long merging paths.
            nxt = (0,) + tuple(max(0, j-r.randint(1, 4)) for j in range(1, n))
        elif mode == 2:
            nxt = tuple(range(1, n)) + (r.randrange(n),)
        elif mode == 3:
            nxt = tuple(r.sample(range(n), n))
        else:
            nxt = tuple(r.randrange(min(n, 4)) for _ in range(n))
        cost = tuple(r.randint(-1000000, 1000000) for _ in range(n))
        jobs = tuple((r.randrange(n), r.randrange(2*n + 16)) for _ in range(18))
        jobs += ((0, 0), (n-1, 1), (0, 2), jobs[0], jobs[-1])
        verify(nxt, cost, jobs)
        verify(nxt, cost, (jobs[0],))


def long_tail():
    # First reach an increasing four-state cycle, then attach single
    # predecessors in reverse order. Every possible tail depth is queried.
    h = 4097
    cycle = (-1000000, 35, -70, 7)
    nxt = tuple(range(1, h + 4)) + (h,)
    cost = tuple(3*i - 9000 for i in range(h)) + cycle
    huge = 10**15

    def answer(s, t):
        d = min(t, max(0, h-s))
        total = d * (2*(3*s-9000) + 3*(d-1)) // 2
        if s+d < h:
            return s+d, total
        offset = s+d-h
        laps, extra = divmod(t-d, 4)
        total += laps * sum(cycle) + sum((cycle + cycle)[offset:offset+extra])
        return h + (offset + extra) % 4, total

    jobs = tuple((j, huge) for j in range(h+3, -1, -1))
    jobs += tuple((0, t) for t in range(h+8))
    jobs += ((h-1, 1), (h, huge), (h+3, huge-1), (0, huge), (0, huge))
    saved = verify(nxt, cost, jobs, tuple(answer(*q) for q in jobs))
    for pair in ((0, huge), (h+3, huge), (25, 13), (0, 0)):
        verify(nxt, cost, (pair,), (answer(*pair),))

    # Sparse index, partial joins into an earlier segment, both sides of
    # each join, and two independent calls with opposite costs.
    sparse = ((2700, huge), (957, huge), (40, 917), (60, 1432),
              (30, 2669), (30, 2670), (20, 4077), (1, huge-7))
    expected = tuple(answer(*q) for q in sparse)
    verify(nxt, cost, sparse, expected)
    verify(nxt, tuple(-v for v in cost), sparse, tuple((s, -v) for s, v in expected))
    assert saved[0] == answer(*jobs[0]) and saved[-1] == answer(*jobs[-1])


def ring():
    # On this ring the first k costs are 1 through k, scaled by 10000.
    period = 37
    nxt = tuple(range(1, period)) + (0,)
    cost = tuple(10000*(i+1) for i in range(period))

    def prefix(t):
        laps, k = divmod(t, period)
        return 5000 * (laps*period*(period+1) + k*(k+1))

    jobs = tuple((i, t) for i in range(period)
                 for t in (10**15, 10**15-1, 2*period, period-1, 0))
    expected = tuple(((i+t) % period, prefix(i+t) - prefix(i)) for i, t in jobs)
    verify(nxt, cost, jobs, expected)
    verify(nxt, cost, jobs[:1], expected[:1])


def islands():
    # Signed constant costs on many separate cycles, including one- and
    # two-state cycles. No traversal is needed for the expected totals.
    nxt, cost, jobs, expected = [], [], [], []
    for i in range(72):
        start = len(nxt)
        width = 1 + i % 13
        charge = (1000000, 0, -1000000)[i % 3]
        nxt.extend(range(start+1, start+width))
        nxt.append(start)
        cost.extend([charge] * width)
        for offset in (width-1, 0):
            for steps in (10**15, 0, 10**15 - 1):
                jobs.append((start+offset, steps))
                expected.append((start + (offset+steps) % width, steps*charge))
    verify(tuple(nxt), tuple(cost), tuple(jobs), tuple(expected))


def zero_laps():
    nxt = (1, 2, 3, 1, 0, 4)
    cost = (100, -9, 2, 7, -6, 3)
    h = 10**15
    # Only the positions within a lap matter once 5, 4 and 0 have passed.
    jobs = ((5, h), (5, h-1), (5, h-2), (1, h), (5, h))
    verify(nxt, cost, jobs, ((2, 88), (1, 97), (3, 90), (2, -9), (2, 88)))


def mixed_joins():
    # Descending branches enter a zero-cost five-cycle within n steps.
    # Every later group of five steps can be removed without any change.
    n = 257
    branches = {150: 88, 180: 91, 210: 135, 230: 171, 255: 222}
    nxt = (1, 2, 3, 4, 0) + tuple(branches.get(i, i-1) for i in range(5, n))
    cost = (19, -8, 10, -4, -17) + tuple(2*i - 217 for i in range(5, n))
    h = 10**15
    jobs = ((2, h), (240, 9), (240, 13), (241, 37), (232, 15),
            (69, h), (208, h-3), (91, 0), (256, h), (212, 10))
    r = Random(9105)
    jobs += tuple((r.randrange(n), r.choice((1, 8, 9, r.randrange(n), h-r.randrange(n))))
                  for _ in range(384))
    reduced = tuple((s, t if t < n else n + (t-n) % 5) for s, t in jobs)
    verify(nxt, cost, jobs, literal(nxt, cost, reduced))


if __name__ == "__main__":
    small()
    long_tail()
    ring()
    islands()
    zero_laps()
    mixed_joins()
    print("OK, exhaustive maps through four states, 512 random graphs and five huge families")

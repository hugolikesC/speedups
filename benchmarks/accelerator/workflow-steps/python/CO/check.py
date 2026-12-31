"""Differential checks and analytic long walks with adversarial discovery order."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    out = []
    for start, steps in queries:
        assert steps <= 512
        route = [start]
        for _ in range(steps):
            route.append(nxt[route[-1]])
        out.append((route[-1], sum(cost[s] for s in route[:-1])))
    return tuple(out)


def verify(nxt, cost, queries, expected):
    result = solve(nxt, cost, queries)
    assert type(result) is tuple and len(result) == len(queries)
    for i, (item, want) in enumerate(zip(result, expected)):
        assert type(item) is tuple and len(item) == 2
        assert type(item[0]) is int and type(item[1]) is int
        assert item == want, (i, queries[i], item, want)
    assert len(result) == len(expected)


def random_checks():
    rng = Random(42957)
    for test in range(448):
        n = rng.randint(1, 64)
        mode = test % 7
        if mode == 0:
            links = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            links = [rng.randrange(i+1) for i in range(n)]
        elif mode == 2:
            links = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 3:
            links = [rng.randrange(n)] * n
        elif mode == 4:
            links = list(range(n))
            rng.shuffle(links)
        elif mode == 5:
            links = [i // 2 for i in range(n)]
        else:
            links = list(range(n))
            for i in range(0, n-1, 2):
                links[i], links[i+1] = i+1, i
        nxt = tuple(links)
        cost = tuple(rng.choice((-1000000, -1, 0, 1000000, rng.randint(-100, 100)))
                     for _ in range(n))
        q = [(rng.randrange(n), rng.randint(0, 3*n+17)) for _ in range(rng.randrange(23))]
        if test % 19:
            q.extend(((0, 0), (n-1, 1), (0, 2), (0, n), (0, 2*n)))
            q.append(rng.choice(q))
        else:
            q.clear()
        queries = tuple(q)
        verify(nxt, cost, queries, literal(nxt, cost, queries))
        single = ((rng.randrange(n), rng.randint(0, 4*n+13)),)
        verify(nxt, cost, single, literal(nxt, cost, single))


def singleton_and_rings():
    huge = 10**15
    queries = ((0, huge), (0, 0), (0, huge-1), (0, huge))
    verify((0,), (-1000000,), queries, tuple((0, -1000000*k) for _, k in queries))
    verify((0,), (-1000000,), ((0, huge),), ((0, -1000000*huge),))

    # Two disconnected circuits. The first has zero net cost, the second
    # adds -15 per lap. Check entry offsets with repeated and mixed queries.
    nxt = (1, 2, 0, 4, 5, 6, 7, 3)
    cost = (-7, 10, -3, 5, -2, -9, -5, -4)
    queries = tuple((s, k) for s in (2, 5, 1, 7, 3, 0, 6, 4, 2)
                    for k in (huge, 0, 1, 2, 7, 8, 9, 10, 11, huge-1))
    expected = []
    for s, k in queries:
        base, length, net = (0, 3, 0) if s < 3 else (3, 5, -15)
        laps, rem = divmod(k, length)
        ring = cost[base:base+length] * 2
        start = s - base
        expected.append((base + (start + rem) % length, laps * net + sum(ring[start:start+rem])))
    verify(nxt, cost, queries, tuple(expected))
    for request, answer in zip(queries, expected):
        verify(nxt, cost, (request,), (answer,))


def backwards_chain():
    # Discover a long chain in reverse. Every new state creates a short
    # run, so an intermediate stop can cross thousands of merge edges.
    tail = 4099
    nxt = tuple(range(1, tail+1)) + (tail,)
    cost = tuple(2*i + 1 for i in range(tail)) + (-13,)
    q = [(s, 10**15) for s in range(tail, -1, -1)]
    q.extend((0, k) for k in range(tail + 5))
    q.extend((s, tail-s+delta) for s in range(0, tail-10, 89) for delta in (-1, 0, 1))
    expected = []
    for start, steps in q:
        end = min(start+steps, tail)
        charge = end*end - start*start - 13*(steps - end + start)
        expected.append((end, charge))
    verify(nxt, cost, tuple(q), tuple(expected))
    verify(nxt, cost, ((0, 10**15),), ((tail, tail**2 - 13*(10**15 - tail)),))


def uneven_trails():
    # Each step adds -71 plus a telescoping potential difference.
    entry = 3079
    length = 13
    n = entry + length
    nxt = tuple(range(1, n)) + (entry,)
    potentials = tuple(i if i % 2 else -i for i in range(n))
    cost = tuple(-71 + potentials[i] - potentials[v] for i, v in enumerate(nxt))
    starts = [entry+6, entry+1, entry-7, entry-12, entry-93]
    rng = Random(568)
    while starts[-1] > 0:
        starts.append(max(0, starts[-1] - rng.randint(1, 95)))
    q = [(s, 10**15) for s in starts]
    q.extend((rng.randrange(n), rng.randrange(n+30)) for _ in range(480))
    q.extend((0, k) for k in (entry-1, entry, entry+1, entry+13, 10**15-1))
    expected = []
    for s, k in q:
        end = s + k
        if end >= entry:
            end = entry + (end-entry) % length
        expected.append((end, -71*k + potentials[s] - potentials[end]))
    verify(nxt, cost, tuple(q), tuple(expected))
    for i in (0, 1, 2, len(starts)-1, -5, -4, -3, -2, -1):
        verify(nxt, cost, (q[i],), (expected[i],))


if __name__ == "__main__":
    random_checks()
    singleton_and_rings()
    backwards_chain()
    uneven_trails()
    print("Verified 448 random instances and four analytic families through 10**15 steps.")

"""Literal walks and independent exact results for long horizons."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


def literal(nxt, cost, queries):
    answers = []
    for start, count in queries:
        assert count <= 512
        route = [start]
        while len(route) <= count:
            route.append(nxt[route[-1]])
        answers.append((route[-1], sum(cost[s] for s in route[:-1])))
    return tuple(answers)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    answers = solve(nxt, cost, queries)
    assert type(answers) is tuple and len(answers) == len(queries)
    for i, pair in enumerate(answers):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (len(nxt), i, queries[i], pair, expected[i])


def tiny_graphs():
    checked = 0
    for n in range(1, 5):
        costs = (1000000, -999999, -23456, 0)[:n]
        for nxt in product(range(n), repeat=n):
            queries = tuple((x, t) for x in reversed(range(n))
                            for t in (0, 1, 8, 9, 12, 35))
            verify(nxt, costs, queries)
            checked += 1
    return checked


def random_cases():
    rng = Random(46287)
    for trial in range(448):
        n = rng.randrange(1, 74)
        mode = trial % 7
        if mode == 0:
            graph = [rng.randrange(n) for _ in range(n)]
        elif mode == 1:
            graph = list(range(n))
            rng.shuffle(graph)
        elif mode == 2:
            graph = list(range(1, n)) + [rng.randrange(n)]
        elif mode == 3:
            graph = [rng.randrange(x + 1) for x in range(n)]
        elif mode == 4:
            graph = [0] + [(x - 1) // 2 for x in range(1, n)]
        elif mode == 5:
            ring = min(n, rng.randrange(1, 10))
            graph = list(range(1, ring)) + [0]
            graph.extend(rng.randrange(i) for i in range(ring, n))
        else:
            graph = list(range(n))
            for x in range(1, n, 2):
                graph[x - 1], graph[x] = x, x - 1

        # State numbers need not reflect the order of discovery.
        perm = list(range(n))
        rng.shuffle(perm)
        relabeled = [0] * n
        for x, y in enumerate(graph):
            relabeled[perm[x]] = perm[y]
        nxt = tuple(relabeled)
        costs = tuple(rng.choice((0, -1000000, 1000000, rng.randrange(-79, 80)))
                      for _ in range(n))
        starts = [rng.randrange(n) for _ in range(rng.randrange(1, n + 1))]
        if trial % 9 == 0:
            starts = starts[:1]
        queries = [(rng.choice(starts), rng.randrange(0, 4*n + 45))
                   for _ in range(rng.randrange(0, 30))]
        if queries and trial % 3 == 0:
            queries.extend((queries[0], queries[-1]))
        verify(nxt, costs, tuple(queries))
        verify(nxt, costs, tuple(queries[:2]))


def long_tail():
    depth = 4097
    circle = (-1000000, 333, -21, 4, -500000)
    nxt = tuple(range(1, depth + len(circle))) + (depth,)
    costs = tuple(2 * i + 1 for i in range(depth)) + circle
    huge = 10**15
    requests = [(0, huge), (0, depth - 1), (0, depth), (0, depth + 1),
                (0, 0), (0, 1), (0, 9), (0, huge)]
    requests.extend((start, t) for start in (1, 17, depth - 20, depth, depth + 4)
                    for t in (0, 8, 9, 10, 20, 41, depth, huge - 2, huge))

    def answer(start, steps):
        # The sum of consecutive odd numbers is a difference of squares.
        taken = min(max(depth - start, 0), steps)
        end = start + taken
        total = end * end - start * start
        if taken == steps:
            return end, total
        phase = end - depth
        rotated = circle[phase:] + circle[:phase]
        laps, extra = divmod(steps - taken, len(circle))
        return (depth + (phase + extra) % len(circle),
                total + laps * sum(circle) + sum(rotated[:extra]))

    expected = tuple(answer(*q) for q in requests)
    for size in (1, 8, len(requests)):
        verify(nxt, costs, tuple(requests[:size]), expected[:size])
    # One shared start, stopping before any state has repeated.
    verify(nxt, costs, tuple((3, k) for k in range(70, 129)))
    # Several small requests on the same long input.
    verify(nxt, costs, ((2, 23), (100, 0), (17, 42), (5, 9)))


def bounded_prefixes():
    # Four groups stop early, share several positions or reach a short
    # cycle. Each new group must start with an empty position map.
    nxt = tuple(range(1, 901)) + (884,)
    costs = tuple(x * 3 - 451 for x in range(901))
    queries = tuple((x, t) for x in (0, 11, 19, 880)
                    for t in (13, 63, 29, 12, 21, 20, 22, 39) * 3)
    verify(nxt, costs, queries)
    verify(nxt, costs, queries[::-1])


def nested_forks():
    edges = [1, 2, 3, 4, 0]

    def branch(size, target):
        start = len(edges)
        edges.extend(range(start + 1, start + size))
        edges.append(target)
        return start

    trunk = branch(48, 1)
    a = branch(25, trunk + 16)
    b = branch(35, trunk + 16)
    c = branch(10, b + 11)
    d = branch(18, b + 11)
    e = branch(30, 1)
    f = branch(11, 2)
    nxt = tuple(edges)
    costs = tuple(17 * x - 915 for x in range(len(nxt)))
    queries = ((1, 203), (trunk, 150), (a, 56), (b, 9), (c, 21),
               (d, 301), (e, 302), (f, 10), (b, 67), (b, 66), (a, 57))
    verify(nxt, costs, queries)
    verify(nxt, costs, queries[::-1])
    verify(nxt, costs, tuple((s, 311) for s, _ in queries))


def merging_tree():
    # Each edge charges a fixed amount plus a telescoping change.
    n = 4096
    flat = -120000
    potential = tuple(i * i // 64 - 7 * i for i in range(n))
    nxt = tuple(i // 2 for i in range(n))
    costs = tuple(flat + potential[i] - potential[nxt[i]] for i in range(n))
    starts = (1, 2, 3, 0, 31, 255) + tuple(range(4095, 2047, -23))
    queries = tuple((s, t) for s in starts for t in (10**15, 9, 12, 10, 11, 13, 0))
    expected = []
    for s, t in queries:
        end = 0 if t >= s.bit_length() else s >> t
        expected.append((end, t * flat + potential[s] - potential[end]))
    verify(nxt, costs, queries, tuple(expected))
    verify(nxt, costs, queries[::7], tuple(expected[::7]))


def separate_rings():
    nxt, costs, queries, expected = [], [], [], []
    for i, size in enumerate((1, 2, 3, 5, 8, 17, 31, 39, 52)):
        base = len(nxt)
        flat = (-800000, 0, 900000)[i % 3]
        for p in range(size):
            successor = (p + 1) % size
            nxt.append(base + successor)
            costs.append(flat + p*p - successor*successor)
            for t in (10**15, 10**15 - 1, 0, 1, size, size + 1, 10**15):
                end = (p + t) % size
                queries.append((base + p, t))
                expected.append((base + end, flat * t + p*p - end*end))
    verify(tuple(nxt), tuple(costs), tuple(queries), tuple(expected))
    verify(tuple(nxt), tuple(costs), tuple(queries[-3:]), tuple(expected[-3:]))


def main():
    verify((0,), (-1000000,), ())
    exhaustive = tiny_graphs()
    random_cases()
    bounded_prefixes()
    nested_forks()
    long_tail()
    merging_tree()
    separate_rings()
    print("Verified", exhaustive, "small graphs, 448 random cases and three large-horizon families.")


if __name__ == "__main__":
    main()

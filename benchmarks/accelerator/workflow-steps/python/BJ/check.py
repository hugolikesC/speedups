"""Independent checks for ordered weighted walks."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))

from candidate import solve


def literal(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        assert steps <= 5000
        path = [start]
        while len(path) <= steps:
            path.append(nxt[path[-1]])
        end = path.pop()
        answers.append((end, sum(cost[v] for v in path)))
    return tuple(answers)


def verify(nxt, cost, queries, expected):
    assert len(nxt) == len(cost)
    assert all(0 <= v < len(nxt) for v in nxt)
    assert all(-1000000 <= c <= 1000000 for c in cost)
    assert all(0 <= v < len(nxt) and 0 <= k <= 10**15 for v, k in queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for query, got, want in zip(queries, actual, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and type(got[1]) is int
        assert got == want, (query, got, want)
    assert actual == expected


def small_graph(rng, n, mode):
    if mode == 0:
        edges = [rng.randrange(n) for _ in range(n)]
    elif mode == 1:
        # Arbitrarily long prefix leading to a cycle.
        edges = list(range(1, n)) + [rng.randrange(n)]
    elif mode == 2:
        # Many merging branches ending at a single fixed point.
        edges = [0] + [rng.randrange(i) for i in range(1, n)]
    elif mode == 3:
        # Independent cycles, including singleton components.
        edges = []
        while len(edges) < n:
            start = len(edges)
            end = min(n, start + rng.randint(1, 9))
            edges.extend(range(start + 1, end))
            edges.append(start)
    elif mode == 4:
        edges = list(range(n))
        rng.shuffle(edges)
    elif mode == 5:
        # Multiple starts joining a common tail before entering a short cycle.
        split = max(1, n // 2)
        edges = list(range(1, split)) + [max(0, split - 3)]
        edges.extend(rng.randrange(split) for _ in range(n - split))
    elif mode == 6:
        edges = [i ^ 1 if (i ^ 1) < n else i for i in range(n)]
    else:
        edges = list(range(n))

    names = list(range(n))
    rng.shuffle(names)
    renamed = [0] * n
    for i, v in enumerate(edges):
        renamed[names[i]] = names[v]
    return tuple(renamed)


def check_random():
    rng = Random(450117)
    for trial in range(512):
        n = rng.randint(1, 65)
        nxt = small_graph(rng, n, trial % 8)
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        if trial % 31 == 0:
            cost = (0,) * n
        m = rng.choice((0, 1, 2, 3, 9, 19, 25, 43))
        queries = [(rng.randrange(n), rng.randint(0, 157)) for _ in range(m)]
        if m > 3:
            start = queries[0][0]
            queries[1:4] = [(start, 0), (start, 1), queries[0]]
            rng.shuffle(queries)
        queries = tuple(queries)
        verify(nxt, cost, queries, literal(nxt, cost, queries))


def check_small_maps():
    # Every transition function through four states, including both sides
    # of the short-walk cutoff and repeated requests at each start.
    for n in range(1, 5):
        cost = tuple((-41) ** i for i in range(n))
        queries = tuple((v, k) for v in range(n) for k in (9, 0, 1, 2, 8, 17, 9))
        for nxt in product(range(n), repeat=n):
            verify(nxt, cost, queries, literal(nxt, cost, queries))


def check_short_cycles():
    h = 10**15
    nxt = (0, 2, 1, 3)
    cost = (-1000000, 700000, -699999, 1000000)
    queries = ((0, h), (1, h), (1, h - 1), (2, h - 1), (3, h), (1, h), (0, 0))
    # Each pair of steps in the alternating component costs one unit.
    expected = (
        (0, -1000000 * h),
        (1, h // 2),
        (2, h // 2 - 1 + 700000),
        (1, h // 2 - 1 - 699999),
        (3, 1000000 * h),
        (1, h // 2),
        (0, 0),
    )
    verify(nxt, cost, queries, expected)


def check_rings():
    h = 10**15
    size = 17
    nxt = tuple(range(1, size)) + (0,)
    queries = tuple(
        (start, steps)
        for start in (11, 0, 16, 3, 11)
        for steps in (h, 0, 1, 16, 17, 18, h - 7)
    )
    for bias in (-999980, 0, 999980):
        # The extra cost at position i is F(i+1)-F(i) with F(0)=F(17)=0.
        def potential(i):
            return i * (i - size)

        cost = tuple(bias + 2 * i + 1 - size for i in range(size))
        expected = []
        for start, steps in queries:
            end = (start + steps) % size
            expected.append((end, steps * bias + potential(end) - potential(start)))
        verify(nxt, cost, queries, tuple(expected))
        verify(nxt, cost, queries[:1], tuple(expected[:1]))


def check_merging_tail():
    h = 10**15
    tail, period = 4097, 5
    trunk = tail + period
    branches = (1, 73, 73, 2015, 3901, tail + 2)
    nxt = tuple(range(1, trunk)) + (tail,) + branches
    base = 111111
    potential = tuple((85 if i % 2 else -85) * i for i in range(len(nxt)))
    cost = tuple(base + potential[v] - potential[i] for i, v in enumerate(nxt))

    def answer(start, steps):
        # Each branch reaches the numbered trunk in exactly one step.
        target = start + steps
        if start >= trunk and steps:
            target = branches[start - trunk] + steps - 1
        if steps and target >= tail:
            target = tail + (target - tail) % period
        return target, base * steps + potential[target] - potential[start]

    starts = (2000, trunk, 0, trunk + 1, trunk + 2, 128, 4096, tail, tail + 4,
              trunk + 3, trunk + 4, trunk + 5, 0)
    queries = []
    for start in starts:
        depth = max(0, tail - start)
        if start >= trunk:
            depth = 1 + max(0, tail - branches[start - trunk])
        for steps in (h, h - 1, 0, 1, 8, 39, 129, 1000, max(0, depth - 1), depth, depth + 1):
            queries.append((start, steps))
    queries = tuple(queries)
    want = tuple(answer(s, k) for s, k in queries)
    verify(nxt, cost, queries, want)
    verify(nxt, cost, tuple(reversed(queries)), tuple(reversed(want)))
    for sample in (
        ((0, h),),
        ((trunk, h), (2000, h - 2)),
        ((1, 132), (100, 700), (trunk, 1)),
        # The sparse search can answer the first two, then must hand the
        # long stem to the forest. Repeat an already answered start.
        ((tail, h), (tail + 1, h - 1), (0, h), (tail, h), (trunk, h)),
        ((tail, h), (tail + 2, h), (trunk + 5, h), (tail + 4, h)),
    ):
        verify(nxt, cost, sample, tuple(answer(s, k) for s, k in sample))
    short = tuple(q for q in queries if q[1] <= 5000)
    assert literal(nxt, cost, short) == tuple(answer(s, k) for s, k in short)


if __name__ == "__main__":
    check_random()
    check_small_maps()
    check_short_cycles()
    check_rings()
    check_merging_tail()
    print("Verified 512 random cases, 288 small maps, signed cycles and a 4097-edge tail")

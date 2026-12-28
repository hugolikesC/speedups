"""Independent small oracles plus end-to-end checks. Run python3 -B check.py."""

from itertools import product
from random import Random

from trial import cases, direct, label, optimized, strong, _prepare, _sweep


def paths(graph, load, i=0):
    if i == len(graph)-1:
        return 0
    prices = []
    for j, cap, cost in graph[i]:
        if cap >= load:
            tail = paths(graph, load, j)
            if tail is not None:
                prices.append(cost + tail)
    return min(prices, default=None)


def subsets(jobs, gap):
    ordered = sorted(jobs)
    best = 0
    for mask in range(1 << len(jobs)):
        chosen = [job for i, job in enumerate(ordered) if mask & (1 << i)]
        if all(a[1]+gap <= b[0] for a, b in zip(chosen, chosen[1:])):
            best = max(best, sum(v for _, _, v in chosen))
    return best


def partitions(samples, tolerance):
    best = [0]
    for end in range(1, len(samples)+1):
        best.append(1 + min(best[i] for i in range(end)
                            if max(samples[i:end])-min(samples[i:end]) <= tolerance))
    return best[-1]


def verify(kind, data, oracle):
    queries = (3, 0, 1, 8, 2, 1, 6, 5, 7, 4, 2**64-1, 0)
    payload = kind, data, queries
    expected = tuple(oracle(data, x) for x in queries)
    for method in (direct, strong, optimized):
        assert method(payload) == expected
        assert method((kind, data, ())) == ()
        assert method((kind, data, (3,))) == expected[:1]

    solve, prove, prepared, keys = _prepare(payload)
    for x in keys:
        answer, through = prove(prepared, x)
        assert through >= x
        assert all(solve(prepared, y) == answer for y in keys if x <= y <= through)


def small():
    verify("route", ((),), paths)
    verify("route", (((1, 2, 4), (1, 7, 4), (2, 5, 20)), ((2, 7, 5),), ()), paths)
    verify("route", ((), ()), paths)
    verify("schedule", (), subsets)
    verify("schedule", ((0, 2, 1), (2, 4, 1), (0, 4, 2), (6, 7, 4)), subsets)
    for size in range(6):
        for seq in product((-2, 0, 3), repeat=size):
            verify("signal", seq, partitions)
    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(12):
            graph = tuple(tuple((j, int(9*rng.random()), int(10*rng.random()))
                                for j in range(i+1, 7) if rng.random() < 0.55)
                          for i in range(7))
            verify("route", graph, paths)
            jobs = []
            for _ in range(7):
                start = int(20*rng.random())
                jobs.append((start, start+1+int(6*rng.random()), int(9*rng.random())))
            verify("schedule", tuple(jobs), subsets)


def allowed(obj, depth=0):
    if type(obj) is tuple:
        return depth < 12 and all(allowed(item, depth+1) for item in obj)
    if type(obj) is int:
        return obj.bit_length() <= 256
    if type(obj) is str:
        return obj.isascii()
    return obj is None or type(obj) in (bool, bytes)


def batch():
    names = label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    batches = [cases(seed) for seed in (1, 2)]
    assert all(a != b for a, b in zip(batches[0].values(), batches[1].values()))
    saved = []
    for seed, group in enumerate(batches, 1):
        assert group == cases(seed)
        assert tuple(group) == ("first", "second", "third", "adverse")
        for key, payload in group.items():
            assert allowed(payload) and len(repr(payload)) < 2**20
            answer = direct(payload)
            assert allowed(answer) and len(answer) == len(payload[2])
            assert optimized(payload) == answer == strong(payload)
            saved.append((payload, answer))
            if key == "adverse":
                assert len(set(answer)) == len(answer)
    for payload, answer in reversed(saved):
        assert optimized(payload) == answer == direct(payload)


def sixth():
    # The sixth witness covers later inputs, even after five singleton spans.
    def fail(data, x):
        raise AssertionError("unnecessary fallback")

    def plan(data, x):
        assert x <= 6
        return x, 10 if x == 6 else x

    result = _sweep(fail, plan, (), (9, 1, 2, 3, 4, 5, 6, 6, 10))
    assert result == (6, 1, 2, 3, 4, 5, 6, 6, 6)


if __name__ == "__main__":
    small()
    sixth()
    batch()
    print("OK")

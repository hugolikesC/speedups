"""Independent small oracles, boundary tests and full-job comparisons."""

from itertools import product

import trial


def reference(kind, data, q):
    if kind == "wrap":
        rows = []
        i = 0
        while i < len(data):
            end = i + 1
            while end < len(data) and sum(data[i:end + 1]) <= q:
                end += 1
            rows.append(end)
            i = end
        return tuple(rows)
    if kind == "jobs":
        selected = []
        for i, cost in enumerate(data):
            if cost <= q:
                selected.append(i)
                q -= cost
        return tuple(selected)
    # Relax all usable directed links one hop at a time.
    n = len(data)
    steps = [0] + [n] * (n - 1)
    for _ in range(n - 1):
        after = steps.copy()
        for u, links in enumerate(data):
            for v, delay in links:
                if delay <= q and steps[u] + 1 < after[v]:
                    after[v] = steps[u] + 1
        if after == steps:
            break
        steps = after
    return tuple(-1 if d == n else d for d in steps)


def valid(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for v in x:
            valid(v, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert x is None or type(x) in (bytes, bool)


def compare(payload, boundaries=False):
    kind, data, queries = payload
    expected = tuple(reference(kind, data, q) for q in queries)
    actual = tuple(f(payload) for f in (trial.direct, trial.strong, trial.optimized))
    assert actual == (expected,) * 3, (payload, expected, actual)
    if boundaries:
        intervals = set()
        for q, row in zip(queries, expected):
            probe = trial._Probe(q)
            assert trial._solver(kind)(data, probe) == row
            assert probe.low <= q < probe.high
            for x in (probe.low, probe.high - 1):
                assert reference(kind, data, x) == row
            intervals.add((probe.low, probe.high))
        intervals = sorted(intervals)
        assert all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:]))
    return actual


def small():
    for size in range(5):
        for data in product((1, 2, 4), repeat=size):
            values = tuple(range(sum(data) + 2))
            for kind in ("wrap", "jobs"):
                compare((kind, data, values[::-1] + values), True)
    links = [(u, v) for u in range(3) for v in range(3) if u != v]
    for weights in product((0, 1, 3), repeat=len(links)):
        graph = tuple(tuple((v, d) for (a, v), d in zip(links, weights) if a == u and d)
                      for u in range(3))
        compare(("hops", graph, (2, 0, 3, 1, 2, 4)), True)
    top = (1 << 256) - 1
    compare(("hops", (((0, 0), (1, top), (1, 7)), ()), (top, 0, 7, 6)), True)
    for kind in ("wrap", "jobs"):
        compare((kind, (top, 1, top), (0, top - 1, 1, top)), True)
        compare((kind, (), ()))
    # Repeated hits between distinct intervals reach the capacity limit.
    compare(("jobs", (1,) * 80, tuple(i // 2 for i in range(160))))
    compare(("jobs", (1,) * 80, tuple(range(80))))


def jobs():
    keys = ("first", "second", "third", "adverse")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    one, two = trial.cases(1), trial.cases(2)
    for name in keys:
        assert one[name] != two[name]
    for seed, cases in ((1, one), (2, two)):
        assert type(cases) is dict and tuple(cases) == keys
        for payload in cases.values():
            replies = compare(payload)
            for obj in (payload, *replies):
                valid(obj)
                assert len(repr(obj)) < 1 << 20
            kind, data, requests = payload
            for n in (1, 13, len(requests) // 2):
                assert trial.optimized((kind, data, requests[:n])) == replies[0][:n]
            saved.append((payload, replies))
        assert cases == trial.cases(seed)
    for payload, replies in reversed(saved):
        assert replies == (trial.direct(payload),) * 3


if __name__ == "__main__":
    small()
    jobs()
    print("ok")

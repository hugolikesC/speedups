"""Run with the target trial.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def reference(colors, limit):
    # Delete redundant samples, always comparing current surviving neighbors.
    ids = list(range(len(colors)))
    j = 1
    while j < len(ids) - 1:
        p, q = colors[ids[j-1]], colors[ids[j]]
        if sum((x - y) ** 2 for x, y in zip(p, q)) <= limit:
            del ids[j]
        else:
            j += 1
    return tuple(ids)


def verify(target, payload):
    kind, rows, queries = payload
    assert type(payload) is tuple and kind == "trail"
    assert type(rows) is tuple and type(queries) is tuple
    assert all(type(q) is int and q >= 0 for q in queries)
    assert all(type(p) is tuple and len(p) == 2 and
               all(type(x) is int for x in p) for p in rows)
    assert len(repr(payload)) <= 2**20
    expected = tuple(reference(rows, q) for q in queries)
    for method in (target.direct, target.strong, target.optimized, special):
        answer = method(payload)
        assert type(answer) is tuple and len(answer) == len(queries)
        for ids in answer:
            assert type(ids) is tuple and all(type(i) is int for i in ids)
        assert answer == expected, (method.__name__, payload, answer, expected)
        assert len(repr(answer)) <= 2**20
        assert method((kind, rows, queries[::-1])) == expected[::-1]
        assert answer == expected
    return len(set(expected)), sum(map(len, expected))


def main():
    spec = spec_from_file_location("reviewed_trial", sys.argv[1])
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    labels = label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            traces, ids = verify(target, job)
            print(seed, name, "points, queries, distinct limits, traces, IDs",
                  len(job[1]), len(job[2]), len(set(job[2])), traces, ids)
    assert all(cases(1)[key] != cases(2)[key] for key in jobs)

    checks = 0
    for n in range(6):
        for points in product(((0, 0), (3, 4), (-3, 4)), repeat=n):
            verify(target, ("trail", points, (25, 0, 36, 24, 35, 0, 37)))
            checks += 1
    points = ((0, 0), (1, 0), (2, 0), (0, 0), (4, 1), (0, 0))
    for queries in ((), (0,), (1, 2, 4, 5, 17, 17, 3), (100, 99, 98)):
        verify(target, ("trail", points, queries))
        checks += 1
    print(checks, "extra cases passed.")


if __name__ == "__main__":
    main()

"""Pass the reviewed trial.py path as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import accumulate
import sys

from workloads import cases, label, special


def reference(payload):
    # Any contiguous sum is an ending prefix minus an earlier prefix.
    _, data, queries = payload
    prefixes = tuple(accumulate(data, initial=0))
    out = []
    for lo, hi, _ in queries:
        lowest = prefixes[lo]
        best = 0
        for i in range(lo + 1, hi + 2):
            best = max(best, prefixes[i] - lowest)
            lowest = min(lowest, prefixes[i])
        out.append(best)
    return tuple(out)


def check_one(target, payload):
    op, data, requests = payload
    assert type(payload) is tuple and type(op) is str and op == "peak"
    assert type(data) is tuple and type(requests) is tuple
    assert all(type(x) is int and -40 <= x <= 40 for x in data)
    for q in requests:
        assert type(q) is tuple and len(q) == 3
        lo, hi, context = q
        assert type(lo) is int and type(hi) is int and context is None
        assert 0 <= lo <= hi < len(data)
    expected = reference(payload)
    assert len(repr(payload)) < 1048576 and len(repr(expected)) < 1048576
    saved = []
    for solver in (special, target.direct, target.strong, target.optimized):
        actual = solver(payload)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (solver.__name__, payload, expected, actual)
        saved.append(actual)
    return expected, saved


def edges():
    yield "peak", (2,), ()
    yield "peak", (-5,), ((0, 0, None),)
    yield "peak", (-8, 7, -4, 5, -12), ((1, 3, None), (4, 4, None),
                                          (0, 3, None), (1, 3, None))
    for n in (9, 15, 16, 17, 31, 32, 33):
        values = (6, -5, -3, 7, -1, 4, -10)
        data = tuple(values[i % len(values)] for i in range(n))
        queries = tuple((lo, hi, None) for lo in reversed(range(n))
                        for hi in range(lo, n))
        yield "peak", data, queries
        yield "peak", (-1,) * n, ((0, n - 1, None),) * 8
        yield "peak", (2,) * n, queries[::7]


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    titles = label()
    assert type(titles) is tuple and len(titles) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in titles)
    saved = []
    snapshots = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for key, payload in jobs.items():
            _, data, queries = payload
            assert len(data) == 144
            assert all(lo // 72 == hi // 72 for lo, hi, _ in queries)
            assert len({hi for _, hi, _ in queries}) == (12 if key == "ordinary" else 144)
            saved.append(check_one(target, payload))
        assert cases(seed) == jobs
        snapshots.append(jobs)
    assert all(snapshots[0][k] != snapshots[1][k] for k in snapshots[0])
    count = 0
    for payload in edges():
        check_one(target, payload)
        count += 1
    for expected, answers in saved:
        assert all(v == expected for v in answers)
    print("ok", len(saved), "generated and", count, "edge jobs")


if __name__ == "__main__":
    main(sys.argv[1])

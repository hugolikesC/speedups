"""Usage: python3 -B check.py path/to/trial.py"""
from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

import workloads


def reference(initial, batches):
    """Follow the steepest outgoing chord, preferring its farthest endpoint."""
    rows = list(initial)
    history = []
    for batch in ((),) + batches:
        for i, value in batch:
            rows[i] = value
        report = []
        p = 0
        while p < len(rows):
            report.append((p, rows[p]))
            best = p + 1
            for i in range(p + 2, len(rows)):
                if (rows[i] - rows[p]) * (best - p) >= (rows[best] - rows[p]) * (i - p):
                    best = i
            p = best
        history.append(tuple(report))
    return tuple(history)


def compare(methods, job):
    _, rows, changes = job
    expected = reference(rows, changes)
    saved = [method(job) for method in methods]
    for method, actual in zip(methods, saved):
        assert type(actual) is tuple
        for report in actual:
            assert type(report) is tuple
            for point in report:
                assert type(point) is tuple and len(point) == 2
                assert all(type(x) is int for x in point)
        if actual != expected:
            raise AssertionError((method.__name__, job, actual, expected))
        assert len(repr(actual)) < 2**20
    return expected


def edge_cases():
    yield (), ((), ())
    yield (7,), (((0, 4), (-1, 7)), ((-1, -9),))
    yield (0, 5, 10, 15), (((1, 6),), ((1, 5),), ((0, 25), (-1, 25)))
    # A falling vertex exposes points on both sides. A high point can
    # subsequently remove old vertices well outside the edited interval.
    yield (0, 8, 14, 15, 33, 15, 12, 7, 0), (
        ((4, -5),), ((2, 40),), ((-1, 60), (0, 40)), ((-9, 0), (-1, 0)))
    # Multiple edits share a chord, with repeated writes and a negative alias.
    yield (10, 2, 3, 4, 1, 5, 10), (
        ((1, 11), (3, 20), (-6, 10)), ((3, 10), (5, 10)), (), ((2, -11),))
    yield tuple(900 - (i - 15) ** 2 for i in range(33)), (
        ((15, -1), (16, -2), (17, -3)), ((1, 2000), (-2, 2000)),
        tuple((i, 2**60 + i) for i in range(33)), ((-1, 0), (0, -2**60)))
    for initial in product((-1, 0, 1), repeat=4):
        yield initial, (((0, 1), (2, -1)), ((-3, 5), (3, -3)), ((1, 0), (-2, 1)))


def main(path):
    if not __debug__:
        raise RuntimeError("Run without -O")
    spec = spec_from_file_location("reference_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (target.direct, target.strong, target.optimized, workloads.special)
    labels = workloads.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = None
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            assert type(job) is tuple and job[0] == "profile"
            assert len(repr(job)) < 2**20
            _, initial, batches = job
            assert type(initial) is type(batches) is tuple and initial[0] == 0
            assert all(type(y) is int and y >= 0 for y in initial)
            for edits in batches:
                assert type(edits) is tuple
                for edit in edits:
                    assert type(edit) is tuple and len(edit) == 2
                    i, v = edit
                    assert type(i) is type(v) is int and 0 < i < len(initial) and v >= 0
            if previous:
                assert job != previous[name]
            saved = compare(methods, job)
            for length in (0, 1, 7, len(batches) - 1):
                prefix = ("profile", initial, batches[:length])
                assert compare(methods, prefix) == saved[:length + 1]
            print(seed, name, len(initial), "settings", len(batches), "revisions")
        assert jobs == workloads.cases(seed)
        previous = jobs

    count = 0
    for rows, edits in edge_cases():
        compare(methods, ("profile", rows, edits))
        count += 1
    print("Passed", count, "additional profiles")


if __name__ == "__main__":
    main(sys.argv[1])

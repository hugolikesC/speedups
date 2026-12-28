"""Run with the path to BG's trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from workloads import cases, label, special


def reference(job):
    tag, initial, live, requests = job
    assert tag == "stock" and type(live) is type(requests) is tuple
    assert type(initial) is tuple and len(initial) == 2
    assert all(type(x) is int for x in initial + live)
    replies = []
    visits = 0
    for edit in requests:
        at, drop, put, read = edit
        assert type(edit) is type(put) is tuple and type(read) is bool
        assert type(at) is type(drop) is int and all(type(x) is int for x in put)
        assert 0 <= at <= at + drop <= len(live)
        live = live[:at] + put + live[at + drop:]
        if read:
            space, skipped = initial
            visits += len(live)
            for change in live:
                if -change > space:
                    skipped -= change
                else:
                    space += change
            replies.append((space, skipped))
    return (tuple(replies), live), visits


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            same(got, want)
    else:
        assert actual == expected


def exercise(job, methods):
    expected, visits = reference(job)
    assert max(len(repr(job)), len(repr(expected))) < 2**20
    saved = []
    for method in methods:
        result = method(job)
        same(result, expected)
        saved.append(result)
    return saved, expected, visits


def edges():
    yield "stock", (0, 0), (), ()
    yield "stock", (0, 3), (), (
        (0, 0, (), True), (0, 0, (-1, 0, -1), True),
        (0, 3, (), True), (0, 0, (-2,), False),
    )
    # Skip a large item, accept a later exact fit, then revise across the cut.
    yield "stock", (10, 7), (-7, -6, -3, -2), (
        (0, 0, (), True), (0, 0, (), True), (0, 2, (-4,), False),
        (1, 0, (-6,), True), (2, 2, (), True), (0, 2, (), True),
    )
    # A smaller new pack can consume space left by a previously rejected tail.
    yield "stock", (13, 0), (-10, -8, -5), (
        (0, 0, (), True), (3, 0, (-3,), True), (0, 1, (-20,), True),
    )
    # Credits can allow later requests to fit even after a rejection.
    yield "stock", (1, 5), (-3, 4, -5), (
        (0, 0, (), True), (1, 1, (), True), (2, 0, (9, -8), True),
    )
    yield "stock", (100, 0), (-2,) * 80, (
        (25, 30, (-6,) * 25, False), (50, 0, (-1,), False),
    )


def random_edits(seed):
    draw = Random(seed).random
    for k in range(24):
        def delta():
            return int(draw() * (30 if k % 2 else 21)) - 20

        data = tuple(delta() for _ in range(int(draw() * 64)))
        size = len(data)
        requests = []
        for _ in range(24):
            at = int(draw() * (size + 1))
            drop = int(draw() * (min(10, size - at) + 1))
            put = tuple(delta() for _ in range(int(draw() * 9)))
            size += len(put) - drop
            requests.append((at, drop, put, draw() < 0.7))
        yield "stock", (int(draw() * 320), k), data, tuple(requests)


def main(path):
    spec = spec_from_file_location("reviewed", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    methods = (target.direct, target.strong, target.optimized, special)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    old = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            results, expected, visits = exercise(job, methods)
            old.append((results, expected))
            print(seed, name, "items", len(job[2]), "edits", len(job[3]),
                  "reads", len(expected[0]), "replay visits", visits)
        assert jobs == cases(seed)
        for job in random_edits(seed):
            exercise(job, methods)
    for job in edges():
        exercise(job, methods)
    for results, expected in old:
        for answer in results:
            same(answer, expected)
    assert all(a != b for a, b in zip(cases(1).values(), cases(2).values()))
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])

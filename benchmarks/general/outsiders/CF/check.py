"""Check the application and the three supplied implementations."""

import importlib.util
from itertools import product
import sys

from workloads import cases, label, special


def peak(rows):
    staged = largest = 0
    for scratch, source in reversed(rows):
        staged += source
        largest = max(largest, staged + scratch)
    return largest


def verify(module, job):
    tag, initial, edits = job
    assert tag == "jobs" and type(initial) is type(edits) is tuple
    rows = list(initial)
    for r in initial:
        assert type(r) is tuple and len(r) == 2
        assert all(type(x) is int and x >= 0 for x in r)
    expected = [peak(rows)]
    for i, r in edits:
        assert type(i) is int and 0 <= i < len(rows)
        assert type(r) is tuple and len(r) == 2
        assert all(type(x) is int and x >= 0 for x in r)
        rows[i] = r
        expected.append(peak(rows))
    expected = tuple(expected)
    saved = []
    for fn in (module.direct, module.strong, module.optimized, special):
        actual = fn(job)
        assert type(actual) is tuple and all(type(v) is int for v in actual)
        assert actual == expected, (fn.__name__, job, expected, actual)
        saved.append(actual)
    return expected, saved


def main(path):
    spec = importlib.util.spec_from_file_location("subject", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(set(names)) == len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    held = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert tuple(jobs) == ("ordinary", "adverse")
        assert jobs == cases(seed)
        for name, job in jobs.items():
            assert len(repr(job)) < 1 << 20
            expected, saved = verify(target, job)
            assert len(repr(expected)) < 1 << 20
            held.append((expected, saved))
            print(seed, name, len(job[1]), "files,", len(job[2]), "edits")
    assert all(cases(1)[key] != cases(2)[key] for key in jobs)

    verify(target, ("jobs", (), ()))
    verify(target, ("jobs", ((0, 0),), ((0, (0, 0)), (0, (7, 0)), (0, (0, 9)))))
    sample = ("jobs", ((4, 10), (20, 5), (2, 8)),
              ((0, (4, 18)), (2, (2, 11)), (2, (2, 11))))
    assert verify(target, sample)[0] == (33, 35, 38, 38)

    # A late peak appears, disappears and moves while the upper bound stays high.
    for n in (7, 8, 9, 16, 17, 33):
        initial = ((2, 6),) * n
        edits = ((n - 1, (1 << 30, 0)), (n - 1, (0, 0)), (0, (0, 0)),
                 (n // 2, (100, 0)), (n // 2, (0, 0)), (n - 2, (2, 13)))
        verify(target, ("jobs", initial, edits))

    choices = ((0, 0), (0, 3), (2, 0), (4, 1))
    for initial in product(choices, repeat=3):
        edits = tuple(edit for i in range(3) for r in choices
                      for edit in ((i, r), (i, initial[i])))
        verify(target, ("jobs", initial, edits))
    assert all(answer == expected for expected, saved in held for answer in saved)
    print("full outputs, order, types and saved replies passed")


if __name__ == "__main__":
    main(sys.argv[1])

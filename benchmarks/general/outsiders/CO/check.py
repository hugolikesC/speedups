"""Compare complete ordered results with a supplied trial module."""

import importlib.util
from itertools import product
import sys

from workloads import cases, label, special


def load(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def simulate(start, events, local=False):
    moves = (0, 1, 2, 3, -1, -2, -3)
    z = start
    for code in events:
        z = z + moves[code] if code else 0
        if local:
            assert 3 <= z <= 9 and code != 0
        if z < 0:
            z = 0
        if z > 12:
            z = 12
    return z


def check(trial, job, local=False):
    kind, histories = job
    expected = trial.direct(job)
    assert type(expected) is tuple and len(expected) == len(histories)
    assert all(type(i) is int for i in expected)
    if kind == "stock":
        assert expected == tuple(simulate(s, e, local) for s, e in histories)
    for fn in (trial.strong, trial.optimized, special):
        values = fn(job)
        assert type(values) is tuple and all(type(i) is int for i in values)
        assert values == expected, (fn.__name__, job, expected, values)
    return values, expected


def main(path):
    trial = load(path)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            assert type(job) is tuple and job[0] == "stock" and type(job[1]) is tuple
            assert len(repr(job)) < 2**20
            for row in job[1]:
                start, events = row
                assert type(row) is tuple and type(start) is int and 0 <= start <= 12
                assert type(events) is bytes and all(code <= 6 for code in events)
                if name == "adverse":
                    assert 3 <= start <= 9
                    assert simulate(start + 1, events) == simulate(start, events) + 1
            saved.append(check(trial, job, name == "adverse"))
            check(trial, (job[0], job[1][::-1]))
            print(seed, name, len(job[1]), "tours", sum(len(e) for _, e in job[1]), "events")
        assert cases(seed) == jobs
    assert all(cases(1)[key] != cases(2)[key] for key in ("ordinary", "adverse"))

    check(trial, ("stock", ()))
    triples = tuple(bytes(codes) for codes in product(range(7), repeat=3))
    for start in range(13):
        check(trial, ("stock", tuple((start, events) for events in triples)))

    # Histories with and without clipping, and resets on both sides of the cut.
    for n in (0, 1, 15, 16, 31, 32, 33, 63, 64, 65, 129, 2049):
        zigzag = bytes((1, 4)) * (n // 2) + bytes((1,)) * (n % 2)
        histories = [(6, zigzag), (0, bytes((3,)) * n), (12, bytes((6,)) * n)]
        for i in (0, n - 33, n - 32, n - 1):
            if 0 <= i < n:
                histories.append((11, zigzag[:i] + bytes(1) + zigzag[i + 1:]))
        check(trial, ("stock", tuple(histories)))
    for kind, maximum, code in (("wrap", 24, 12), ("sensor", 15, 16)):
        events = bytes(range(1, code + 1)) * 7
        check(trial, (kind, ((0, b""), (maximum, events), (1, events + bytes(1) + events))))
    assert all(actual == expected for actual, expected in saved)
    print("All checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])

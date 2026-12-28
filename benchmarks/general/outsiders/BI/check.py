"""Run with the path to trial.py as the first argument."""

import importlib.util
from itertools import product
import sys

from workloads import cases, label, special


def exhaustive(payload):
    """Enumerate actual paths in small intervals, including ties."""
    _, items, events = payload
    rows = list(items)
    answers = []
    for edit, l, r in events:
        if edit:
            rows[l] = r
        elif l == r:
            answers.append(None)
        else:
            best = [None] * 4
            for path in product((0, 1), repeat=r - l + 1):
                cost = sum(rows[l + j][2 * x + y]
                           for j, (x, y) in enumerate(zip(path, path[1:])))
                pair = 2 * path[0] + path[-1]
                if best[pair] is None or cost < best[pair]:
                    best[pair] = cost
            answers.append(tuple(best))
    return tuple(answers)


def tiny():
    plain = (16, 18, 18, 16)
    blank = (16, 3, 18, 1)
    dense = (16, 52, 18, 50)
    yield 2, (), ((0, 0, 0),)
    yield 2, (blank,), ((1, 0, dense),)
    yield 2, (blank, dense), ((0, 0, 2), (0, 1, 1), (0, 0, 2))
    # Repeatedly create and remove common modes at both ends and inside.
    ask = tuple((0, l, r) for l in range(8) for r in range(l, 8))
    events = list(ask)
    for i, row in ((3, blank), (3, plain), (0, dense), (6, dense), (0, plain),
                   (4, (0, 0, 0, 0)), (5, (4, 1, 0, 2)), (5, (4, 1, 0, 2))):
        events.append((1, i, row))
        events.extend(ask)
    yield 2, (plain,) * 7, tuple(events)
    yield 2, ((1, 6, 5, 3), blank, (3, 8, 1, 2), dense,
              (1, 1, 1, 2), (0, 7, 9, 0), (8, 5, 2, 4)), tuple(events)


def check(target, payload, brute=False):
    wanted = target.direct(payload)
    if brute:
        assert wanted == exhaustive(payload)
    for method in (target.direct, target.strong, target.optimized, special):
        got = method(payload)
        assert type(got) is tuple and got == wanted, (method.__name__, payload)
        for entry in got:
            assert entry is None or (type(entry) is tuple and len(entry) == 4
                                     and all(type(x) is int for x in entry))
    return got, wanted


def main(path):
    spec = importlib.util.spec_from_file_location("reviewed", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    saved = []
    previous = {}
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        for name, job in jobs.items():
            assert job != previous.get(name)
            previous[name] = job
            assert type(job) is tuple and job[0] == 2
            _, rows, events = job
            assert type(rows) is type(events) is tuple
            for e in events:
                assert type(e) is tuple and len(e) == 3
                op, l, r = e
                assert type(op) is type(l) is int and op in (0, 1)
                assert (0 <= l < len(rows) if op else
                        type(r) is int and 0 <= l <= r <= len(rows))
            for m in rows + tuple(r for op, _, r in events if op):
                assert type(m) is tuple and len(m) == 4
                assert all(type(c) is int for c in m)
                assert 1 <= m[3] <= 128 and m == (16, m[3] + 2, 18, m[3])
            answer, direct = check(target, job)
            assert max(len(repr(job)), len(repr(answer))) < 2 ** 20
            saved.append((answer, direct))
            print(seed, name, len(rows), "lines", len(answer), "queries",
                  len(events) - len(answer), "edits")
        assert jobs == cases(seed)
    for job in tiny():
        check(target, job, True)
    assert all(old == wanted for old, wanted in saved)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])

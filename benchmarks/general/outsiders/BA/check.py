"""Differential checks against a reviewed trial file supplied as an argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from workloads import cases, label, special


def oracle(job):
    _, checks, rules, records = job
    rows = []
    for size in records:
        flags = []
        for rule in rules:
            ok = True
            for i in rule:
                axis, required = checks[i]
                if size[axis] < required:
                    ok = False
            flags.append(int(ok))
        rows.append(bytes(flags))
    return tuple(rows)


def compare(target, job):
    original = repr(job)
    expected = oracle(job)
    assert len(original) < 2**20 and len(repr(expected)) < 2**20
    for method in (target.direct, target.strong, target.optimized, special):
        actual = method(job)
        assert type(actual) is tuple and all(type(row) is bytes for row in actual)
        assert actual == expected, (method.__name__, job, actual, expected)
        assert repr(job) == original
    return expected


def validate(job):
    assert type(job) is tuple and len(job) == 4
    kind, checks, rules, records = job
    assert kind == "kits" and type(kind) is str
    for group in (checks, rules, records):
        assert type(group) is tuple and group
        assert all(type(pair) is tuple and len(pair) == 2 for pair in group)
        assert all(type(x) is int for pair in group for x in pair)
    assert all(axis in (0, 1) and minimum > 0 for axis, minimum in checks)
    assert all(0 <= i < len(checks) for rule in rules for i in rule)
    assert all(checks[i][0] == 0 and checks[j][0] == 1 for i, j in rules)
    assert all(w > 0 and h > 0 for w, h in records)


def edges(target):
    checks = ((0, 3), (1, 4), (0, 5), (0, 3), (1, 6))
    rules = ((), (0, 1), (1, 0), (0, 2, 0), (1, 1), (2, 4), (3, 1), (0, 1))
    sizes = ((3, 4), (4, 3), (5, 4), (5, 6), (2, 3), (3, 4), (1, 9), (8, 8))
    for count in (0, 1, 2, 3, 7, 8):
        replies = compare(target, ("kits", checks, rules, sizes[:count]))
        if count:
            assert replies[0] == bytes((1, 1, 1, 0, 1, 0, 1, 1))
    compare(target, ("kits", (), (), sizes))
    compare(target, ("kits", (), ((),) * 5, sizes))
    compare(target, ("kits", checks, ((0,), (2,), (4,)), sizes))
    grid = tuple(product(range(1, 8), repeat=2))
    compare(target, ("kits", checks, rules[::-1], grid))
    compare(target, ("kits", checks, rules, grid[::-1]))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in descriptions)
    saved = []
    a, b = cases(1), cases(2)
    for seed, data in ((1, a), (2, b)):
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, job in data.items():
            assert a[name] != b[name]
            validate(job)
            result = compare(target, job)
            saved.append((special(job), result))
            _, checks, rules, records = job
            print(seed, name, len(records), "sources", len(rules), "frames",
                  len(checks), "checks", sum(map(sum, result)), "matches")
    edges(target)
    assert all(saved_row == expected for saved_row, expected in saved)
    print("All image size checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])

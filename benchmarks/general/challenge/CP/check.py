"""Usage: python3 -B check.py path/to/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def equal(actual, expected):
    assert type(actual) is type(expected)
    if type(actual) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            equal(a, b)
    else:
        assert actual == expected


def oracle(job):
    op, column, data, requests = job
    if op == "line":
        lines = column.split(b"\n")
        return tuple(lines[i] if i < len(lines) else None for i in requests)
    result = []
    for label, i, j in requests:
        selected = tuple(row for key, row in zip(column, data) if key == label)
        if op == "gap":
            result.append(selected[j] - selected[i] if j < len(selected) else None)
        else:
            result.append(selected[i:] if j is None else selected[i:i + j])
    return tuple(result)


def edge_cases():
    huge = 1 << 200
    for n in range(7):
        for seq in product((10, 33), repeat=n):
            yield "line", bytes(seq), None, (n, 1, 0, n + 1, huge, 0, 2)
    for n in (1023, 1024, 1025, 2048):
        for suffix in (b"", b"\n", b"\n\n", b"\r\nabc\n" * 400):
            yield "line", b"x" * n + suffix, None, (1, 0, 399, 799, 800, 801, 2)
    yield "line", b"\n" * 4097, None, (4097, 4098, 0, 1024, 2049)
    for n in range(7):
        for seq in product((0, 255), repeat=n):
            qs = tuple((code, a, b) for code in (0, 77, 255)
                       for b in reversed(range(n + 2)) for a in range(b + 1))
            yield "gap", bytes(seq), tuple(range(-n, 0)), qs + ((0, 0, huge),)
    yield "page", (), (), (("a", 0, 1), (0, huge, None), ("b", 0, 0))
    for n in (1, 127, 128, 129, 600):
        labels = (0,) * (n - 1) + ("z",)
        records = ((True, 1, b"x"),) * (n - 1) + ((False, 0, b""),)
        queries = ((0, 0, 1), (0, n - 1, 2), ("z", 0, 1), (0, 0, None),
                   (0, 1, None), (0, huge, 1), ("z", 0, 0))
        yield "page", labels, records, queries
        yield "page", labels, records, ((0, 0, 1), ("a", 0, 1), ("b", 0, 1),
                                         ("c", 0, 1), ("z", 0, 1), (0, 0, 1))
    for seed in (1, 2):
        draw = Random(seed).random
        names = (1, "1", "red", "blue")
        labels = tuple(names[int(draw() * 4)] for _ in range(1024))
        data = tuple((int(draw() * 6), None) for _ in labels)
        requests = tuple((names[int(draw() * 4)], int(draw() * 80), int(draw() * 30))
                         for _ in range(32))
        yield "page", labels, data, requests + (("red", 12, None), (1, 0, None))
    for op, col, data in (("gap", b"", ()), ("page", (), ()), ("line", b"", None)):
        yield op, col, data, ()


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for key, job in jobs.items():
            expected = oracle(job)
            for method in (trial.direct, trial.strong, trial.optimized, competitor):
                equal(method(job), expected)
            saved.append((competitor(job), expected))
            print(seed, key, len(expected))
    count = 0
    for job in edge_cases():
        expected = oracle(job)
        equal(competitor(job), expected)
        equal(trial.optimized(job), expected)
        count += 1
    for answer, expected in reversed(saved):
        equal(answer, expected)
    print(count, "additional cases passed")


if __name__ == "__main__":
    main(sys.argv[1])

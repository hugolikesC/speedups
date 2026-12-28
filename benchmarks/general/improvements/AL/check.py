"""Differential replay with the two inspected source modules as arguments."""

import importlib.util
from itertools import product
import sys

from improved import improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def strings(alphabet, longest):
    return tuple(bytes(t) for n in range(longest + 1) for t in product(alphabet, repeat=n))


def small_jobs():
    pats = strings(b"a?\xff", 4)
    for text in strings(b"a\xff", 4):
        yield "log", text, pats
    yield "log", b"\x00?\xff??", (b"?\xff", b"???", b"", b"\x00??", b"???\xff??", b"?\xff")
    tests = tuple(product((0, 1), (0, 1, 255)))
    requests = ((),) + tuple((t,) for t in tests) + tuple(product(tests, repeat=2))
    yield "catalog", (b"", b""), requests
    cols = tuple(bytes(t) for t in product((0, 255), repeat=3))
    for data in product(cols, repeat=2):
        yield "catalog", data, requests
    cells = tuple(product(range(3), range(2)))
    footprints = []
    for subset in range(1, 1 << len(cells)):
        shape = tuple(cell for i, cell in enumerate(cells) if subset >> i & 1)
        if min(x for x, _ in shape) == min(y for _, y in shape) == 0:
            footprints.append(shape)
    footprints.extend((((0, 0), (0, 0)), ((0, 2), (1, 0)), ((3, 0), (0, 1))))
    for t in product(b".#", repeat=6):
        yield "floor", (bytes(t[:3]), bytes(t[3:])), tuple(footprints)
    for tag, source in (("log", b""), ("floor", (b".",)), ("catalog", (b"",))):
        yield tag, source, ()


def seams(b):
    # Include an early match crossing a seam and one entirely in the overlap.
    text = bytearray(b"z" * (2 * b + 73))
    text[b-2:b+3] = b"AxByC"
    text[2*b+1:2*b+4] = b"DxE"
    text[-1] = 255
    data = bytes(text)
    yield "log", data, (b"A?B", b"B?C", b"D?E", b"??D?", b"?\xff?", b"??\xff",
                         b"A" + b"?" * (b + 2) + b"D", b"D?E", b"?z?", b"ABC",
                         b"?" * len(data), b"?" * (len(data) + 1), b"",
                         b"z" + b"?" * (len(data) - 2) + b"\xff",
                         b"z" + b"?" * (len(data) - 2) + b"A")
    marks = (b - 1, b, b + 1, 2*b, 2*b + 2)
    columns = tuple(bytes(pos) + b"\xff" + bytes(2*b + 2 - pos) for pos in marks)
    singles = tuple(((f, 255),) for f in range(len(marks)))
    yield "catalog", columns, singles + ((), ((0, 1), (1, 1)), ((2, 127), (2, 255)),
                                        ((0, 0), (3, 255), (2, 0)), singles[0])
    w = 32
    height = 2 * (b // w) + 7
    rows = tuple(bytes(35 if (3*x + y) % 11 == 0 else 46 for x in range(w))
                 for y in range(height))
    shapes = (((0, 0),), ((0, 2), (2, 0)), ((31, 0), (0, 4)), ((32, 1), (0, 0)),
              ((0, 0), (0, b // w)), ((0, height - 1), (3, 0)),
              ((0, height), (0, 0)), ((0, 1), (1, 0), (1, 1)))
    for board in (rows, (b"." * w,) * height, (b"#" * w,) * height,
                  (b"." * w,) * (height - 1) + (b"#" * w,)):
        yield "floor", board, shapes
    yield "floor", (b".",) * (b + 3) + (b"#",), (((0, 0), (0, 1)), ((1, 0), (0, 0)))


def main(trial, rival):
    methods = (trial.strong, trial.optimized, rival.competitor, improved)
    saved = []
    jobs = 0
    count = 0

    def compare(job):
        nonlocal jobs, count
        expected = trial.direct(job)
        assert type(expected) is tuple and len(expected) == len(job[2])
        assert all(type(value) is int for value in expected)
        for method in methods:
            actual = method(job)
            assert type(actual) is tuple and all(type(v) is int for v in actual)
            assert actual == expected, (jobs, method.__name__, actual, expected)
            saved.append((actual, expected))
        jobs += 1
        count += len(expected)
        return expected

    for seed in (1, 2):
        for label, job in trial.cases(seed).items():
            values = compare(job)
            print("seed", seed, label, "answers", len(values), "absent", values.count(-1))
    for job in small_jobs():
        compare(job)
    b = 4096
    for job in seams(b):
        compare(job)

    # Known work from the geometry of a first-band hit and a complete miss.
    n = 4*b + 9
    col = bytes(37) + b"\xff" + bytes(n - 38)
    query = ((0, 200), (1, 200), (2, 200))
    assert compare(("catalog", (col,) * 3, (query,))) == (37,)
    print("Early catalog predicate bytes, bands and full masks", 3*b, 3*n)
    assert compare(("log", b"axc" + bytes(n - 3), (b"a?c",))) == (0,)
    print("Early log predicate bytes, bands and full masks", 2*(b + 2), 2*n)

    # Every band needs both predicates. The halo and the setup repeat on each miss.
    assert compare(("log", b"a" * n, (b"a?c",))) == (-1,)
    print("Absent log predicate bytes, bands and full masks", 2*(n + 4*2), 2*n)
    wide = b"a" + b"?" * (b - 2) + b"c"
    assert compare(("log", b"a" * n, (wide,))) == (-1,)
    print("Wide absent predicate bytes, bands and full masks", 2*(n + 3*(b - 1)), 2*n)

    # Make sure a late complete match can survive several block transitions.
    assert compare(("log", b"a" * (n - 1) + b"c", (b"a?c",))) == (n - 3,)
    for actual, expected in saved:
        assert actual == expected
    print("PASS", jobs, "jobs", count, "answers per method", len(saved), "saved tuples")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("Supply the original program and its competitor")
    main(load("program", sys.argv[1]), load("rival", sys.argv[2]))

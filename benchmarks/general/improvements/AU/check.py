"""Compare complete replies using the two reviewed reference modules."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from pathlib import Path
import sys

from improved import improved


def load_module(name, filename):
    spec = spec_from_file_location(name, Path(filename))
    if spec is None or spec.loader is None:
        raise ImportError(filename)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def queries(count, lengths=(0, 1, 7, 8, 9)):
    return tuple((s, n, (s - n) * (1 << 70)) for s in range(count)
                 for n in lengths)


def edges():
    for kind in ("layout", "dither", "dispatch", "inventory"):
        yield kind, 2, (), ((1, 99, -7), (0, 0, 1))
        yield kind, 2, (1,), ()
        yield kind, 2, (1,), queries(2, (0,))

    # Exact fits, drift across the schedule boundary and merging paths.
    yield "layout", 255, (255, 1, 253, 2), queries(8, (1, 32, 33))
    yield "layout", 255, (1,), ((0, 255, 1), (0, 256, 2), (255, 0, 3))
    yield "layout", 29, (4, 13, 3, 2, 4, 12, 2, 1, 3), queries(30, (1, 2, 39))
    yield "layout", 47, (1,) * 61, queries(48, (80,))
    yield "layout", 127, (1,) * 131, ((127, 1, 0),)

    # Sparse, overlapping windows that cross the modular origin. Three
    # prefix thresholds coincide across zero and full-scale levels.
    yield "dither", 4096, (1, 0, 4096, 3, 8), tuple(
        ((k * 12 + z) % 4096, 7 + z, -k)
        for z in range(4) for k in (-4, -1, 0, 2, 7, 100, 103, 341))
    # Every requested row is distinct. Sorting gives no reuse here.
    yield "dither", 4093, (2, 1), tuple(
        (i * 149 % 4093, 1, i) for i in range(64))
    yield "dither", 13, (0, 0, 0), queries(13)
    yield "dither", 12, (1, 0, 12, 3), queries(12, (1, 3, 17))
    yield "dither", 12, (1, 0, 12, 3), queries(12, (1, 2))
    yield "dither", 50, (7, 3, 16, 24), queries(50, (2, 19))
    huge = 2**80
    yield "dither", huge, (13, huge, 7), (
        (0, 1, 6), (huge - 1, 3, 9), (huge - 2, 1, 5), (huge - 20, 4, -2))

    # Sparse masks, wrap past worker 255, joined paths and short batches.
    yield "dispatch", 1, (1, 1, 5), queries(1)
    yield "dispatch", 256, (1 << 255, 1, 7), (
        (1, 1, 0), (255, 6, 1), (254, 0, -1))
    yield "dispatch", 256, (1 << 255, (1 << 300) | 9), queries(256, (1,))
    yield "dispatch", 256, (2**256 - 1, 1, 7), (
        (1, 1, 0), (255, 6, 1), (254, 0, -1))
    all64 = 2**64 - 1
    yield "dispatch", 64, (all64, 1 << 31) + (all64,) * 30, queries(64, (3,))
    row = (65535, 65535, 273, 31, 2301, 127, 511, 32767)
    yield "dispatch", 16, row, queries(16, (0, 1, 2, 9, 33))
    row = (2**32 - 1, 65793, 2**32 - 1, 2**32 - 1)
    yield "dispatch", 32, row, queries(32, (1, 2, 7, 17))
    yield "dispatch", 13, (8191, 8191, 8191), queries(13, (1, 31, 80))
    yield "dispatch", 11, (287, 1023, 1985, 1942), queries(11, (2, 20))

    # Equal and excessive prefix range, both directions, delayed events.
    yield "inventory", 0, (255, -255, 0, -3, 2), queries(1)
    for signs in (1, -1):
        for changes in ((-2, 1, 4, -2), (3, -3, 3, 2), (5, -5), (1, -1),
                        (2, -1, 4, -11, 0, 255, -255), (0, 0, 0)):
            yield "inventory", 5, tuple(signs * x for x in changes), queries(6)
    yield "inventory", 300, (2, -1) * 100, tuple(
        (s, 5, -s) for s in range(201, 281, 2))
    yield "inventory", 1000, (9, -7), ((100, 100, 5), (991, 2, -10))
    yield "inventory", 10000, (1,) * 126, queries(8, (1,))
    yield "inventory", 7, (1, -3, 1), queries(8, (0, 1, 50))


def exhaustive():
    for width in range(1, 5):
        for row in product(range(1, width + 1), repeat=3):
            yield "layout", width, row, queries(width + 1)
    for scale in range(1, 5):
        for row in product(range(scale + 1), repeat=3):
            yield "dither", scale, row, queries(scale)
    for row in product(range(1, 8), repeat=3):
        yield "dispatch", 3, row, queries(3)
    for capacity in range(5):
        for row in product((-2, 0, 2), repeat=3):
            yield "inventory", capacity, row, queries(capacity + 1)


def equal(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is tuple:
        return len(actual) == len(expected) and all(
            equal(x, y) for x, y in zip(actual, expected))
    return actual == expected


def verify(name, job, methods):
    baseline = methods[0](job)
    saved = []
    for fn in methods[1:]:
        found = fn(job)
        if not equal(found, baseline):
            if type(found) is tuple:
                for i, (x, y) in enumerate(zip(found, baseline)):
                    if not equal(x, y):
                        raise AssertionError((name, fn.__name__, job[:3],
                                              job[3][i], x, y))
            raise AssertionError((name, fn.__name__, "reply shape"))
        saved.append(found)
    return baseline, saved


def main(paths):
    if len(paths) != 2:
        raise SystemExit("Supply the trial.py and competitor.py paths in order")
    trial = load_module("trial", paths[0])
    challenge = load_module("challenge", paths[1])
    methods = (trial.direct, trial.strong, trial.optimized,
               challenge.competitor, improved)
    retained = []
    visible_queries = 0
    for seed in (1, 2):
        for key, job in trial.cases(seed).items():
            retained.append(verify((seed, key), job, methods))
            visible_queries += len(job[3])
    print("Visible seed jobs", len(retained), "requests", visible_queries)
    for name, jobs in (("Boundary and adverse", edges()), ("Exhaustive", exhaustive())):
        count = requests = 0
        for job in jobs:
            verify((name, count), job, methods)
            count += 1
            requests += len(job[3])
        print(name, "jobs", count, "requests", requests)
    for expected, saved in retained:
        if not all(equal(value, expected) for value in saved):
            raise AssertionError("Changed a retained reply")
    print("All five methods agree on full values, types and order. Saved replies intact.")


if __name__ == "__main__":
    main(sys.argv[1:])

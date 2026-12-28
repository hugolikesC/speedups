"""Run python3 -B check.py /path/to/trial.py against a reviewed implementation."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected), (type(actual), type(expected))
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def examples():
    for kind in ("quote", "trip", "pixel"):
        yield kind, (), (), ((2, None),)
    yield ("quote", ((1, 2), (2, 3)), ((), ((1, 0), (1, 3), (2, 6), (3, 1)),
            ((1, 4), (1, 4)), ((3, 0),)),
           ((1, None), (2, None), (2, 0), (3, 0), (1, 6), (1, 6), (3, None)))
    yield ("trip", ((1, (2, 1)), (2, (1, 0)), (3, (3, 1))),
           ((1, 0), (1, 11), (2, 11), (3, 9), (4, 8), (1, 11)),
           ((1, (4, 4)), (2, None), (4, (2, 5)), (2, (3, 0)), (3, None),
            (1, None), (2, None), (4, (4, 3)), (1, (4, 8))))
    layers = ((1, (21, 255)), (2, (255, 128)), (3, (7, 63)))
    edits = ((3, None), (4, (12, 254)), (1, None), (3, (3, 0)),
             (2, None), (1, (0, 1)), (1, (255, 1)), (1, (0, 255)))
    yield "pixel", layers, ((), (1,), (1, 3, 2), (4, 4, 3), (1, 2, 1)), edits
    yield "pixel", layers, ((1, 1), (1, 2, 1), (1, 3, 2)), edits
    rows = ((1,), (1, 2), (1, 2, 2, 3), (1, 3, 4, 3))
    # Same alpha with a different gray should reuse an unrounded tail.
    change_front = tuple((1, (g, a)) for a in range(256) for g in (13, 254))
    yield "pixel", layers, rows, change_front + edits + change_front[:24]


def varied(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind in ("trip", "quote", "pixel"):
        def sample():
            if kind == "quote":
                return pick(100)
            if kind == "trip":
                return pick(12), pick(15)
            return pick(256), pick(256)

        def job():
            if kind == "trip":
                return pick(12), pick(14)
            if kind == "quote":
                return tuple((pick(12), pick(6)) for _ in range(pick(10)))
            return tuple(pick(12) for _ in range(pick(10)))

        initial = tuple((j, sample()) for j in range(8))
        jobs = tuple(job() for _ in range(23))
        edits = tuple((pick(12), sample() if pick(4) else None) for _ in range(115))
        yield kind, initial, jobs, edits


def check(target):
    saved = []
    tests = list(examples())
    for seed in (1, 2):
        tests.extend(target.cases(seed).values())
        tests.extend(varied(seed))
    for data in tests:
        before = repr(data)
        expected = target.direct(data)
        result = competitor(data)
        exact(result, expected)
        exact(target.strong(data), expected)
        exact(target.optimized(data), expected)
        assert repr(data) == before
        saved.append((result, expected))
    for data, (old, expected) in zip(reversed(tests), reversed(saved)):
        exact(competitor(data), expected)
        exact(old, expected)
    print("passed", len(tests), "panels and", sum(len(a) for a, _ in saved), "frames")


if __name__ == "__main__":
    spec = importlib.util.spec_from_file_location("reviewed", sys.argv[1])
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    check(module)

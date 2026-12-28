"""Compare with a supplied trial.py, including exact result types."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import _bands, competitor


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for item, wanted in zip(actual, expected):
            exact(item, wanted)
    else:
        assert actual == expected


def check(trial, job):
    expected = trial.direct(job)
    actual = competitor(job)
    exact(actual, expected)
    exact(trial.strong(job), expected)
    exact(trial.optimized(job), expected)
    return actual, expected


def generated(trial, seed):
    saved = []
    for job in trial.cases(seed).values():
        op, data, arg, windows = job
        actual, expected = check(trial, job)
        saved.append((actual, expected))
        union = len(set(i for a, b in windows for i in range(a, b)))
        if op == "upper":
            processed = (len(data) if len(data) <= 64 * len(windows)
                         else sum(b - a for a, b in windows))
        else:
            gap = {"rgb": 64, "sales": 0, "rises": 32}[op]
            processed = sum(b - a + int(op == "rises" and a > 0)
                            for a, b, _ in _bands(set(windows), gap))
        print(seed, op, len(windows), len(set(windows)), union, processed,
              sum(map(len, actual)))
    for actual, expected in reversed(saved):
        exact(actual, expected)


def boundaries(trial, seed):
    draw = Random(seed).random
    data = bytes(int(draw() * 256) for _ in range(512))
    palette = tuple(bytes((i, 255 - i, i // 2)) for i in range(256))
    book = tuple((b"", b"A", b"A\0B", bytes((i,)) * 9)[i % 4] for i in range(256))
    records = tuple((i - 100, -i % 13 - 6, 10**24 + i, i % 4 == 0)
                    for i in range(len(data)))
    for windows in ((), ((0, 0),), ((0, 1),), ((0, 31), (31, 31)),
                    ((17, 49), (4, 4), (17, 49)),
                    ((0, 1), (33, 34), (67, 69), (133, 134), (199, 220)),
                    ((0, 5), (5, 110), (2, 4), (5, 110), (512, 512), (510, 512)),
                    ((401, 501), (0, 511), (15, 29), (15, 29), (512, 512))):
        check(trial, ("rgb", data, palette, windows))
        check(trial, (data, book, windows))
        check(trial, ("sales", records, None, windows))
        check(trial, ("upper", data, None, windows))
        for threshold in (-3, 0, 1, 101, 255, 256, 10**20):
            check(trial, ("rises", data, threshold, windows))
    for job in (("rgb", b"", palette, ((0, 0),)),
                ("sales", (), None, ((0, 0),)),
                ("sales", ((True, False, 7, False),), None, ((0, 1),)),
                (data, (b"",) * 256, ((0, 512), (200, 241))),
                ("sales", ((0, 1, 0, True),) * 12, None, ((2, 12), (0, 7)))):
        check(trial, job)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    print("seed operation windows distinct union competitor_source result_items")
    for seed in (1, 2):
        generated(trial, seed)
        boundaries(trial, seed)
    for n in range(7):
        windows = tuple((a, b) for a in range(n + 1) for b in range(a, n + 1))
        for signal in product((0, 1), repeat=n):
            check(trial, ("rises", bytes(signal), 1, windows))
    print("All values, orders and types matched.")


if __name__ == "__main__":
    main(sys.argv[1])

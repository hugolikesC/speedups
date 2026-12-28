"""Run python3 -B check.py path/to/trial.py on the reviewed module."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from competitor import competitor


def compare(target, case):
    expected = target.direct(case)
    actual = competitor(case)
    assert actual == expected == target.strong(case) == target.optimized(case)
    assert type(actual) is tuple and len(actual) == len(case[2])
    for item, (_, pages) in zip(actual, case[2]):
        assert type(item) is tuple and len(item) == 2
        assert type(item[0]) is int and type(item[1]) is bytes
        assert len(item[1]) == sum(map(len, pages))
    return actual, expected


def edges():
    # Two equal initial output bytes can hide different dither carries.
    tile = bytes((1, 1, 3))
    yield "dither", 5, ((0, (tile,)), (3, (tile,)))
    for kind in ("columns", "dither", "stock"):
        yield kind, 1, ()
        yield kind, 1, ((0, ()), (0, (b"", b"")))
        for limit in (1, 3, 255):
            high = limit - (kind == "dither")
            states = range(high + 1) if limit <= 3 else (0, 1, 127, 254, high)
            codes = ((0, 125, 126, 127, 128, 129, 254, 255) if kind == "stock"
                     else sorted({0, 1, max(0, limit - 1), limit}))
            jobs = []
            for length in range(1, 4):
                for word in product(codes, repeat=length):
                    page = bytes(word)
                    for state in states:
                        jobs.append((state, (page,)))
                    jobs.append((0, (page, b"", bytes(word), page[::-1])))
            yield kind, limit, tuple(jobs)
        # Unique leading sample, followed by repeated pages across job boundaries.
        fresh = tuple(bytes((i, i + 1)) for i in range(16))
        tail = (b"", bytes((255, 1, 0)), bytes((2, 254, 0))) * 8
        yield kind, 255, ((1, fresh + tail), (254, tail), (0, tail[::-1]))


def main(path):
    spec = spec_from_file_location("review_target", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        for case in target.cases(seed).values():
            saved.append(compare(target, case))
    jobs = batches = 0
    for case in edges():
        actual, _ = compare(target, case)
        if batches == 0:
            assert actual == ((0, bytes((0, 0, 255))), (3, bytes((0, 255, 0))))
        batches += 1
        jobs += len(actual)
    assert all(actual == expected for actual, expected in saved)
    print("Matched", len(saved), "generated batches and", jobs, "jobs in", batches,
          "edge batches, with exact output types")


if __name__ == "__main__":
    main(argv[1])

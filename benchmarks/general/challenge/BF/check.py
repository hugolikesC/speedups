"""Compare complete replies with a reviewed trial.py supplied on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
import sys

from competitor import competitor


def equal(a, b):
    assert type(a) is type(b), (type(a), type(b))
    if type(a) is tuple:
        assert len(a) == len(b)
        for x, y in zip(a, b):
            equal(x, y)
    else:
        assert type(a) is int and a == b, (a, b)


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)

    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            original = repr(job)
            expected = target.direct(job)
            equal(target.strong(job), expected)
            equal(target.optimized(job), expected)
            answer = competitor(job)
            equal(answer, expected)
            assert repr(job) == original
            saved.append((answer, expected))
            print(seed, name, "batches", len(answer), "actions",
                  sum(n * len(word) for n, word in job[-1]))

    def test(job):
        equal(competitor(job), target.direct(job))

    for cap in range(1, 9):
        sizes = sorted({1, cap, (cap + 1) // 2})
        lots = tuple((n, bytes(word)) for word in product(sizes, repeat=3)
                     for n in (0, 1, 13, 31)) + ((15, b""),)
        for load in (0, cap // 2, cap):
            test(("pack", cap, load, lots))
    test(("pack", 7, 7, ()))
    test(("pack", 1000, 999, ((501, bytes((2, 3))), (0, b""), (3, b"\x01"))))

    words = [bytes(w) for length in range(5) for w in product(b"FLR", repeat=length)]
    words.extend([b"FFLFFFR", b"FFRFFL", b"F" * 31, b"RFLFRF", b"FLLFR", b"FRFL"])
    patrol = tuple((7, w) for w in words) + ((0, b"F"), (129, b"FFLFR"))
    for side in (2, 3, 6):
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            for x, y in ((0, 0), (side - 1, side - 1), (1, 0)):
                test(("patrol", side, (x, y, dx, dy), patrol))

    for size in range(1, 5):
        batches = tuple((17, pair) for pair in product(range(1, 1 << size), repeat=2))
        for cursor in range(size):
            test(("route", size, cursor, ((0, (1,)), (9, ())) + batches))
    test(("route", 9000, 8999, ((57, (2, 5, 16)), (0, (1,)), (100, (1, 2)))))

    # Analytic answers avoid expanding very long inputs.
    n = 10**15 + 3
    count = (n - 1) // 3
    equal(competitor(("pack", 10, 0, ((n, b"\x03"),))), (((n - 3 * count) * 3, count),))
    equal(competitor(("route", 5, 3, ((n, (4,)),))), ((3, n),))
    x = n - 3 * count
    if count % 2:
        x = 3 - x
    pose = (x, 1, 1 - 2 * (count % 2), 0)
    equal(competitor(("patrol", 4, (0, 1, 1, 0), ((n, b"F"),))), ((pose, count),))
    for answer, expected in saved:
        equal(answer, expected)
    print("All comparisons passed.")


if __name__ == "__main__":
    main(sys.argv[1])

"""Pass the path to the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from competitor import competitor, _drops


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            exact(x, y)
    else:
        assert type(expected) is int and actual == expected, (actual, expected)


def compare(target, job, all_methods=False):
    truth = target.direct(job)
    answer = competitor(job)
    exact(answer, truth)
    if all_methods:
        exact(target.strong(job), truth)
        exact(target.optimized(job), truth)
    return answer, truth


def grid(target):
    counts = []
    for op, alphabet, length in (
        ("pages", (0, 1, 4, 9), 4),
        ("jobs", ((0, 0), (0, 3), (2, 1), (1, 2), (4, 0)), 4),
        ("pulses", (0, 1, 2, 4), 5),
    ):
        pairs = tuple((x, y) for x in range(6, -1, -1)
                      for y in (range(7) if x % 2 else range(6, -1, -1)))
        count = 0
        for items in product(alphabet, repeat=length):
            data = (2, items) if op == "pages" else items
            compare(target, (op, data, pairs))
            count += 1
        counts.append(count)
    return counts


def boundaries(target):
    limit = 2**256-1
    pairs = ((0, 0), (limit, limit), (1, limit), (limit, 1), (0, 0))
    for op, data in (
        ("pages", (1, ())), ("pulses", ()), ("jobs", ()),
        ("pages", (limit, (0, limit, 0, limit, 1, 0))),
        ("jobs", ((0, limit), (limit, 0), (1, 1), (0, 0))),
        ("pulses", (limit, 0, limit, 1, limit-1, 0)),
    ):
        compare(target, (op, data, ()), True)
        compare(target, (op, data, pairs), True)

    # A fresh rearm position for every request but unchanged start indices.
    series = (100, 8, 7, 6, 5, 4, 3, 2, 1, 100)
    sweep = tuple((v, 50) for v in range(8, 0, -1))
    answer, _ = compare(target, ("pulses", series, sweep), True)
    assert answer == ((0, 9),)*8
    compare(target, ("pulses", series, ((0, 50), (8, 100))*12), True)

    # Alternating binding resources force long walks before link construction.
    jobs = tuple((1, 9+i%5) if i % 2 else (9+i%5, 1) for i in range(64))
    requests = ((8, 8), (9, 1), (1, 9), (8, 8), (9, 9), (8, 10))
    requests += tuple((i*13 % 103, i*31 % 109) for i in range(96))
    compare(target, ("jobs", jobs, requests), True)
    for costs in zip(*jobs):
        want = [next((j for j in range(i+1, len(costs)) if costs[j] < c),
                     len(costs)) for i, c in enumerate(costs)]
        assert _drops(costs) == want


def main(path):
    source = spec_from_file_location("reviewed_trial", path)
    target = module_from_spec(source)
    source.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        cases = target.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        for job in cases.values():
            saved.append(compare(target, job, True))
    boundaries(target)
    counts = grid(target)
    for answer, truth in saved:
        exact(answer, truth)
    print("Eight supplied jobs, boundaries and retained replies passed.")
    print("49 requests per small input, counts by operation:", counts)


if __name__ == "__main__":
    main(argv[1])

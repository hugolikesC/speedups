"""Run with python3 -B check.py /path/to/trial.py on a reviewed source file."""

import importlib.util
import sys

from competitor import competitor


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert got == expected


def extra():
    yield "pack", (), ()
    yield "count", (), (((0,), 0), ((), 0))
    yield "pack", ((0, 13), (1, 8), (0, 19)), (
        ((6, 4), 3), ((5, 4), 1), ((5, 4), 3))
    for op, values, base in (
        ("pack", (0, 13, 1 << 120), 1),
        ("count", (b"", bytes(range(256)), b"\xff\0\xff"), 0),
        ("title", ("", "oak", "pine", "a long green tablecloth"), 3),
    ):
        rows = tuple(((0, 4, 0, 7)[i % 4], values[i % len(values)])
                     for i in range(80))

        def profile(a, b, c):
            return tuple(base + d for d in (a, 1, 2, 3, b, 5, 6, c))

        a, b, c = profile(0, 2, 4), profile(0, 3, 5), profile(1, 4, 6)
        requests = [(a, 0), (c, 1), (a, 9), (a, 10), (a, 80), (b, 1),
                    (b, 79), (b, 80), (c, 76), (c, 80), (b, 16), (a, 80),
                    (a + (99,), 80), (b, 0)]
        # More than 16 settings on one group, including a return to evicted data.
        requests.extend((profile(i, 2, 4), 10 + i) for i in range(35))
        requests.extend(((a, 80), (c, 12), (a, 2), (b, 80), (a, 80)))
        if op == "count":
            requests.append((profile(255, 255, 255), 80))
        yield op, rows, tuple(requests)


def main(path):
    spec = importlib.util.spec_from_file_location("trial_under_test", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            expected = target.direct(job)
            result = competitor(job)
            exact(result, expected)
            exact(target.strong(job), expected)
            exact(target.optimized(job), expected)
            saved.append((job, result, expected))
            print(seed, name, len(expected), sum(map(len, expected)))
        assert target.cases(seed) == jobs
    for job in extra():
        expected = target.direct(job)
        result = competitor(job)
        exact(result, expected)
        saved.append((job, result, expected))
    for job, result, expected in reversed(saved):
        exact(competitor(job), expected)
        exact(result, expected)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])

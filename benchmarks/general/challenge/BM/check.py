"""Run python3 -B check.py path/to/trial.py with assertions enabled."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert type(actual) is int and actual == expected


def edge_cases():
    m = (1 << 256) - 1
    for operation in ("wrap", "admit", "route"):
        yield operation, (), ()
        yield operation, (), (m, 0, m, 1)
    yield "wrap", (5, 3, 6), (8, 10, 7, 8, 13, 14, 0, 5, 6, 11)
    yield "wrap", (m, 1, 1, m, 3), (m, 0, m - 1, 2, 1, 0, 3)
    yield "admit", ((9, 2), (4, 6), (3, 8), (1, 2), (6, 11)), (0, 4, 2, 1, 3, 0, 9)
    yield "admit", ((1, m), (1, m), (3, 2)), (m, m - 1, 0, m - 2, m - 1)
    yield "route", ((1, 2),), (m, 0, 20)
    yield "route", ((1, 1), (1, 1)), (0, m)
    yield "route", ((0, 0), (3, 4), (3, 4), (6, 8), (0, 0)), (6, 10, 4, 5, 0, 11, 5)
    yield "route", ((-m, m), (m, -m), (0, 0)), (m, 0, m - 1)


def random_cases(seed):
    rng = Random(seed)
    for n in (0, 1, 2, 3, 11, 37):
        settings = list(range(55)) + [0, 5, 5, 3, 40]
        rng.shuffle(settings)
        settings = tuple(settings)
        yield "wrap", tuple(rng.randrange(1, 25) for _ in range(n)), settings
        yield "admit", tuple((rng.randrange(1, 20), rng.randrange(1, 120))
                             for _ in range(n)), settings
        yield "route", tuple((rng.randrange(-25, 26), rng.randrange(-25, 26))
                             for _ in range(n)), settings


def main(path):
    spec = spec_from_file_location("trial_under_review", path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    jobs = list(edge_cases())
    for seed in (1, 2):
        samples = target.cases(seed)
        assert tuple(samples) == ("first", "second", "third", "adverse")
        jobs.extend(samples.values())
        jobs.extend(random_cases(seed))
    saved = []
    for job in jobs:
        tag, rows, settings = job
        expected = target.direct(job)
        for run in (target.strong, target.optimized, competitor):
            got = run(job)
            same(got, expected)
        saved.append((got, expected))
        same(competitor((tag, rows, settings[::-1])), expected[::-1])
        same(competitor((tag, rows, ())), ())
    for got, expected in saved:
        same(got, expected)
    print("Passed", len(jobs), "jobs plus reversed and empty settings")


if __name__ == "__main__":
    main(argv[1])

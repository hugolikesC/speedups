"""Compare a supplied trial.py with the independent solver, including types."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def exact(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError((type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((len(actual), len(expected)))
        for a, b in zip(actual, expected):
            exact(a, b)
    elif actual != expected:
        raise AssertionError((actual, expected))


def compare(trial, job):
    expected = trial.direct(job)
    for solve in (competitor, trial.strong, trial.optimized):
        exact(solve(job), expected)
    return expected


def extra(seed):
    rng = Random(seed)
    top = (1 << 256) - 1
    boundary = (0, 1, 8, 9, 10, top - 1, top, 0, top, 2, 3, 4, 1)
    for op, data in (
        ("wrap", ()), ("wrap", (top, 1, 1, top)), ("wrap", (3, 2, 4, 1)),
        ("sensor", ()), ("sensor", (0, -top, top, 0, -1, 0, -1)),
        ("sensor", (7, 7, 7, 8, -3, 7, 7, 5, -4)),
        ("asof", ()), ("asof", (0, 0, 2, 9, 9, 9, top)),
        ("route", ((),)), ("route", ((), ())),
        ("route", (((0, 0), (1, 9), (2, 1), (1, 1)), ((3, 1),), ((3, 1),), ())),
        ("route", (((1, 0), (3, top)), ((0, 0), (2, 0)), ((3, 0), (1, 0)), ())),
    ):
        yield op, data, ()
        yield op, data, boundary
    for _ in range(24):
        n = rng.randrange(1, 14)
        graph = tuple(tuple((rng.randrange(n), rng.randrange(51))
                            for _ in range(rng.randrange(9))) for _ in range(n))
        queries = tuple(range(52)) + tuple(range(51, -1, -1))
        queries += tuple(rng.randrange(53) for _ in range(32))
        yield "route", graph, queries
        yield "sensor", tuple(rng.randrange(-31, 32) for _ in range(34)), queries
        yield "wrap", tuple(rng.randrange(1, 21) for _ in range(34)), queries
        yield "asof", tuple(sorted(rng.randrange(52) for _ in range(64))), queries


def main(path):
    spec = spec_from_file_location("submitted_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    # Four boundary crossings, then 28 different widths in one stable band.
    step = ("wrap", (100,) * 10, (100, 200, 300, 400) + tuple(range(500, 528)))
    after = compare(trial, step)
    exact(after[4:], ((5, 10),) * 28)
    saved = []
    count, queries = 1, len(step[2])
    for seed in (1, 2):
        jobs = trial.cases(seed)
        for name in ("first", "second", "third", "adverse"):
            job = jobs[name]
            expected = compare(trial, job)
            saved.append((competitor(job), expected))
            print(seed, job[0], "queries", len(expected), "distinct answers", len(set(expected)))
        for job in extra(seed):
            compare(trial, job)
            count += 1
            queries += len(job[2])
    for answer, expected in saved:
        exact(answer, expected)
    print("Passed", len(saved), "supplied jobs and", count, "extra jobs with",
          queries, "extra queries.")


if __name__ == "__main__":
    main(argv[1])

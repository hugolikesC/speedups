"""Check complete ordered replies against the trial file given on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def check_job(trial, payload):
    tag, rules, rows = payload
    assert tag == "clip"
    expected = tuple(all(a * x + b * y <= c for a, b, c in rules) for x, y in rows)
    for call in (trial.direct, trial.strong, trial.optimized, special):
        result = call(payload)
        assert type(result) is tuple and len(result) == len(rows)
        for i, (actual, wanted) in enumerate(zip(result, expected)):
            if type(actual) is not bool or actual != wanted:
                raise AssertionError((call.__name__, rules, rows[:i + 1], wanted, actual))
    return expected


def edge_cases():
    yield (), ()
    yield (), ((0, 0), (-1, 4), (9, 9))
    yield ((0, 0, 0),), ((0, 0), (7, 9))
    yield ((0, 0, -1),), ((0, 0), (1, 1))
    yield ((0, 2, 4),), ((10, 1), (10, 2), (10, 3))
    yield ((3, 0, 0),), ((0, 3), (1, 0), (0, 0))
    yield ((1, 2, 7), (1, 2, 7)), ((3, 2), (3, 3), (7, 0), (7, 1), (-1, 4))
    yield ((1, 0, 3), (0, 1, 4), (2, 3, 18)), ((3, 4), (3, 5), (4, 4))
    yield ((1, 1, 4), (2, 1, 5)), ((2, 1), (2, 2), (2, 0), (2, 1))
    yield ((-1, 1, 0), (2, -1, 4)), tuple((x, y) for x in range(-5, 6)
                                           for y in range(-5, 6))
    # Repeated crossings, multiple failures, an accepted interruption and reversal.
    rules = ((1, 0, 4), (0, 1, 4), (1, 1, 6))
    pattern = ((5, 2), (3, 4), (1, 5))
    yield rules, pattern * 20 + ((0, 0), (5, 5)) + pattern[::-1] * 20


def main(path):
    spec = spec_from_file_location("target_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    descriptions = label()
    assert type(descriptions) is tuple and len(descriptions) == 2
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in descriptions)
    prev = None
    saved = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ("ordinary", "adverse")
        assert cases(seed) == jobs
        for name, job in jobs.items():
            assert prev is None or job != prev[name]
            assert type(job) is tuple and len(repr(job)) < 2**20
            for items, width in ((job[1], 3), (job[2], 2)):
                assert type(items) is tuple
                for row in items:
                    assert type(row) is tuple and len(row) == width
                    assert all(type(x) is int and x >= 0 for x in row)
            answer = check_job(trial, job)
            saved.append((special(job), answer))
            print(seed, name, len(answer), "quotes,", sum(answer), "feasible")
        prev = jobs
    count = 0
    for rules, rows in edge_cases():
        check_job(trial, ("clip", rules, rows))
        count += 1
    for old, expected in saved:
        assert old == expected
    print("Passed", len(saved), "generated jobs and", count, "edge cases")


if __name__ == "__main__":
    main(argv[1])

"""Compare complete ordered results with a separately supplied trial.py."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def load(path):
    spec = importlib.util.spec_from_file_location("reviewed_trial", path)
    target = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(target)
    return target


def verify_types(result, job):
    assert type(result) is tuple and len(result) == 1 + len(job[3])
    for row in result:
        assert type(row) is tuple and len(row) == len(job[2])
        assert all(type(value) is int for value in row)


def compare(target, job):
    reference = target.direct(job)
    verify_types(reference, job)
    for fn in (target.strong, target.optimized, competitor):
        answer = fn(job)
        verify_types(answer, job)
        assert answer == reference, (job[0], fn.__name__)
    return answer, reference


def extra(rng):
    # Duplicated lines, changes of rule, and return to an older rate.
    table = ((1, 7), (3, 20), (113, 0), (211, 0))
    lines = (((2, 1), (2, 1), (3, 3)), ((2, 4),), ())
    changes = ((0, (1, 17)), (0, (1, 7)), (2, (113, 1)), (0, (1, 17)),
               (1, (0, 100)), (2, (97, 0)), (0, (1, 7)), (0, (1, 7)))
    yield "basket", table, lines, changes

    # A broad edit always invalidates the first transition.
    keys = tuple(bytes([0, i % 4, 1, 0, i % 3]) for i in range(30))
    yield "keypad", (0,) * 12, keys, tuple((0, 1 + i % 2) for i in range(32))

    # Every changed width requires a new grid mapping. All four corners exist.
    samples = tuple(rng.randint(-200, 200) for _ in range(48))
    points = tuple((i % 20, 19 - i % 20) for i in range(32))
    yield "height", (6,) + samples, points, tuple((0, 8 if i % 2 == 0 else 6)
                                                 for i in range(24))

    for _ in range(48):
        count = rng.randrange(12)
        records = tuple((rng.randrange(12), rng.randrange(9)) for _ in range(9))
        views = tuple(tuple((rng.randrange(9), rng.randrange(8))
                            for _ in range(rng.randrange(6))) for _ in range(count))
        edits = tuple((rng.randrange(9), (rng.randrange(12), rng.randrange(9)))
                      for _ in range(rng.randrange(40)))
        # A record can be used both as a product and as a rule.
        yield "basket", records, views, edits

        n = rng.randint(1, 9)
        graph = tuple(rng.randrange(n) for _ in range(n * 4))
        paths = tuple(bytes(rng.randrange(4) for _ in range(rng.randrange(16)))
                      for _ in range(count))
        edits = tuple((rng.randrange(n * 4), rng.randrange(n))
                      for _ in range(rng.randrange(40)))
        yield "keypad", graph, paths, edits

        grid = (6,) + tuple(rng.randint(-20, 20) for _ in range(48))
        views = tuple((rng.randrange(20), rng.randrange(20)) for _ in range(count))
        edits = tuple((0, rng.choice((6, 8))) if i % 9 == 0 else
                      (rng.randint(1, 48), rng.randint(-20, 20))
                      for i in range(rng.randrange(40)))
        yield "height", grid, views, edits


def main(path):
    target = load(path)
    saved = []
    total = 0
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ("first", "second", "third", "adverse")
        for name, job in jobs.items():
            saved.append(compare(target, job))
            total += 1
            if name == "adverse":
                table, edits = job[1], job[3]
                slot = edits[0][0]
                assert all(s == slot for s, v in edits)
                states = {table[slot]} | {v for s, v in edits}
                print(seed, len(states), "distinct promotion states in", len(edits) + 1)
        for job in extra(Random(seed)):
            compare(target, job)
            total += 1
    assert all(actual == expected for actual, expected in saved)
    print(total, "complete typed histories passed, including", len(saved), "saved jobs")


if __name__ == "__main__":
    main(sys.argv[1])

"""Run with the reviewed trial.py path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from competitor import competitor


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, e in zip(actual, expected):
            exact(a, e)
    else:
        assert type(actual) is int and actual == expected


def counts(payload, result):
    """Infer reusable transitions from answers, independently of the implementation."""
    kind, records, queries = payload
    paths = set(result)
    if kind == "queue":
        begin = [0] + [i for i, (drain, _) in enumerate(records)
                       if i and drain >= max(queries)]
        work = 0
        for a, b in zip(begin, begin[1:] + [len(records)]):
            local = {tuple(i for i in drops if a <= i < b) for _, drops in paths}
            work += (b - a) * len(local)
        return len(paths), len(paths) * len(records), work
    arcs = set()
    visits = 0
    for path in paths:
        if kind == "layout":
            path = (0,) + path
        visits += len(path) - 1
        arcs.update(zip(path, path[1:]))
    return len(paths), visits, len(arcs)


def stress(trial, seed):
    draw = Random(seed).random
    for n in (0, 1, 2, 7, 26):
        for _ in range(6):
            limits = tuple(int(50 * draw()) for _ in range(40)) + (0, 1, 50, 0)
            # Loops, equal points and nonmonotone distances.
            points = tuple((int(9 * draw()) - 4, int(9 * draw()) - 4) for _ in range(n))
            boxes = tuple(1 + int(70 * draw()) for _ in range(n))
            jobs = tuple((int(61 * draw()), int(31 * draw())) for _ in range(n))
            for kind, data in (("layout", boxes), ("trail", points), ("queue", jobs)):
                for qs in ((), (0, 0), limits, limits[::-1]):
                    payload = (kind, data, qs)
                    exact(competitor(payload), trial.direct(payload))


def main(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    print("seed case queries distinct answers visits refreshes")
    for seed in (1, 2):
        for name, job in trial.cases(seed).items():
            expected = trial.direct(job)
            for method in (trial.strong, trial.optimized, competitor):
                actual = method(job)
                exact(actual, expected)
            saved.append((actual, expected))
            print(seed, name, len(job[2]), len(set(job[2])), *counts(job, actual))
        stress(trial, seed)

    for kind, alphabet in (("layout", (1, 2, 9)),
                           ("trail", ((0, 0), (2, 0), (0, -1))),
                           ("queue", ((0, 0), (0, 3), (2, 1), (8, 2)))):
        for data in product(alphabet, repeat=4):
            payload = (kind, data, (8, 1, 5, 0, 3, 2, 6, 4, 7, 1))
            exact(competitor(payload), trial.direct(payload))
    for actual, expected in saved:
        exact(actual, expected)
    print("All ordered values, nested types and saved replies passed.")


if __name__ == "__main__":
    main(sys.argv[1])

"""Run against the reviewed trial.py supplied as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations, product
from random import Random
import sys

from competitor import competitor


def same(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for x, y in zip(got, expected):
            same(x, y)
    else:
        assert type(expected) is int and got == expected


def verify(trial, payload, all_methods=False):
    expected = trial.direct(payload)
    answer = competitor(payload)
    same(answer, expected)
    if all_methods:
        same(trial.strong(payload), expected)
        same(trial.optimized(payload), expected)
        same(competitor(payload), answer)
    return answer, expected


def route_checks(trial):
    # Every transition between three-stop graphs, including merges and cycles.
    graphs = tuple(product(range(3), repeat=3))
    for old in graphs:
        for new in graphs:
            batch = tuple((i, value) for i, value in enumerate(new) if value != old[i])
            verify(trial, ("shuttle", 3, old, (batch, (), tuple(enumerate(old)))))
    # Consecutive swaps, then a fork, repeated writes, and a restored link.
    for old in permutations(range(5)):
        links = list(old)
        batches = []
        for a, b in ((0, 1), (1, 4), (3, 0), (4, 2)):
            links[a], links[b] = links[b], links[a]
            batches.append(((a, links[a]), (b, links[b])))
        batches.extend((((0, links[1]),), ((0, 0), (0, 4), (1, 3)), tuple(enumerate(old))))
        verify(trial, ("shuttle", 5, old, tuple(batches)))


def edge_checks(trial):
    verify(trial, ("order", 3, (0, 1, 2, 101, 1, 11, 0, 1, 0, 125, 5000),
                   ((), ((6, 1), (10, 10000), (0, 4), (10, 0)),
                    ((1, 0), (7, 0)), ((9, 5000), (9, 0), (9, 5000)),
                    ((1, 1), (4, 1), (9, 4999)))), True)
    verify(trial, ("layers", 2, (0, 255, 255, 0, 0, 255),
                   ((), ((2, 7), (5, 99)), ((0, 255), (1, 0)),
                    ((0, 127), (1, 128), (2, 250), (4, 1)),
                    ((5, 255), (3, 0), (1, 254), (1, 1)))), True)
    for tag, initial in (("order", (1, 7, 0, 0)), ("layers", (0, 3, 4)),
                         ("shuttle", (0,))):
        verify(trial, (tag, 1, initial, ()))
        verify(trial, (tag, 1, initial, ((), ((0, 0), (0, 0)), ())))
    route_checks(trial)


def varied_jobs(seed):
    rng = Random(seed)
    for n in (1, 2, 7, 31, 67):
        for tag, limits in (
            ("layers", (256,) * (3 * n)),
            ("order", (31,) * n + (100001,) * n + (5,) * n + (10001,) * 5),
            ("shuttle", (n,) * n),
        ):
            initial = tuple(rng.randrange(m) for m in limits)
            batches = []
            for length in (0, 1, 2, 3, n, 3 * n, 0, 2, 1):
                indices = [rng.randrange(len(limits)) for _ in range(length)]
                batches.append(tuple((i, rng.randrange(limits[i])) for i in indices))
            yield tag, n, initial, tuple(batches)


def check(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    for seed in (1, 2):
        for name, payload in trial.cases(seed).items():
            answer, expected = verify(trial, payload, True)
            saved.append((answer, expected))
            print(seed, name, len(answer), "frames,", sum(map(len, answer)), "rows")
        for job in varied_jobs(seed):
            verify(trial, job, True)
    edge_checks(trial)
    for old, expected in saved:
        same(old, expected)
    print("OK")


if __name__ == "__main__":
    check(sys.argv[1])

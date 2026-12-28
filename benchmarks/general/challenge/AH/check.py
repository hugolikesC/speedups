"""Compare every returned value and its exact type with an inspected trial."""

import importlib.util
from itertools import product
from random import Random
import sys

from competitor import competitor


def same(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert got == expected, (got, expected)


def extras(seed):
    rng = Random(seed)
    choose = rng.randrange
    for n in (1, 5, 23):
        def leg(i):
            nxt = choose(i + 1, n + 1)
            return (-1 if nxt == n else nxt, choose(50), choose(1, 10))

        yield ('parcel', tuple(leg(i) for i in range(n)),
               tuple((choose(n), choose(40)) for _ in range(25)),
               tuple((i, leg(i)) for i in (choose(n) for _ in range(90))))
        yield ('caption', tuple(choose(1, 16) for _ in range(n)),
               tuple((choose(1, 20), tuple(choose(n) for _ in range(choose(17))))
                     for _ in range(24)),
               tuple((0 if t % 11 else choose(n), choose(1, 6)) for t in range(100)))
        ranges = [sorted((choose(n + 1), choose(n + 1))) for _ in range(50)]
        yield ('booking', tuple(choose(7) for _ in range(n)),
               tuple((lo, hi, choose(1, 7), choose(1, 8)) for lo, hi in ranges),
               tuple((choose(n), choose(7)) for _ in range(110)))


def edges():
    for kind in ('booking', 'caption', 'parcel'):
        yield kind, (), (), ()
    # The two tails rejoin. Rerouting leaves both arrivals unchanged until
    # a previously unused leg changes. A third row stays on the old route.
    yield ('parcel', ((1, 0, 1), (3, 0, 2), (3, 0, 2), (-1, 9, 1)),
           ((0, 0), (0, 7), (1, 0), (-1, 11)),
           ((0, (2, 0, 1)), (2, (3, 8, 10)), (1, (3, 40, 2)),
            (3, (-1, 0, 3)), (0, (-1, 1, 1)), (2, (3, 1, 1))))
    yield ('caption', (2, 1, 6, 9),
           ((4, (0, 1, 0, 2)), (7, (2, 1)), (2, ()), (1, (0, 0))),
           ((0, 6), (0, 2), (0, 2), (3, 1), (0, 6), (1, 9), (0, 2), (0, 6)))
    # Every 4-slot binary capacity table, interval and useful length.
    rows = tuple((a, b, 1, length) for a in range(5) for b in range(a, 5)
                 for length in range(1, 6))
    for initial in product((0, 1), repeat=4):
        edits = tuple(e for i, v in enumerate(initial)
                      for e in ((i, 1-v), (i, 1-v), (i, v)))
        yield 'booking', initial, rows, edits


def main(path):
    spec = importlib.util.spec_from_file_location('reviewed_trial', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []
    extra = 0
    for seed in (1, 2):
        data = trial.cases(seed)
        assert tuple(data) == ('first', 'second', 'third', 'adverse')
        for job in data.values():
            expected = trial.direct(job)
            actual = competitor(job)
            same(actual, expected)
            same(trial.strong(job), expected)
            same(trial.optimized(job), expected)
            saved.append((actual, expected))
        for job in extras(seed):
            same(competitor(job), trial.direct(job))
            extra += 1
    for job in edges():
        same(competitor(job), trial.direct(job))
        extra += 1
    for actual, expected in reversed(saved):
        same(actual, expected)
    print(len(saved), 'trial jobs and', extra, 'additional jobs matched in full.')


if __name__ == '__main__':
    main(sys.argv[1])

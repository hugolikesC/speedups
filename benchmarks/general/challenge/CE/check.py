"""Run with the path to the reviewed trial.py as the only argument."""

import importlib.util
from random import Random
import sys

from competitor import competitor


def exact(actual, expected):
    if type(actual) is not type(expected):
        raise AssertionError((type(actual), type(expected)))
    if type(expected) is tuple:
        if len(actual) != len(expected):
            raise AssertionError((len(actual), len(expected)))
        for x, y in zip(actual, expected):
            exact(x, y)
    elif actual != expected:
        raise AssertionError((actual, expected))


def hand_checks():
    yield ('dependencies',
           (('a', ('b', 'x', 'c')), ('b', ('a', 'd')), ('a', ('ignored',)), ('c', ('b',))),
           ('x', 'a', 'a')), (('x', -1), ('a', 0), ('b', 1), ('c', 3), ('d', -1))
    yield ('picking', (('A', 2), (7, 2), ('A', 5)),
           (('A', 1), ('Q', 2), ('A', 4), (7, 5), ('A', 3), ('A', 2))), (
               (((0, 1),), 0), ((), 2), (((0, 1), (2, 3)), 0), (((1, 2),), 3),
               (((2, 2),), 1), ((), 2))
    yield ('transcript', ((2, 19), ('a', 17), ('a', 16), (2, 15)),
           ((3, (2,)), (0, ('a', 'a', 2)), (2, ('a', 'a')), (100, ()), (1, (2, 'a')))), (
               (15,), (17, 16, 15), (), (), ())


def extra(seed):
    rand = Random(seed).random
    keys = (0, -7, 1 << 100, 'a', 'b', 'c', 99, '17', 17)

    def draw(n):
        return int(n * rand())

    def key():
        return keys[draw(len(keys))]

    for n in (0, 1, 2, 7, 63, 64, 65, 127, 128, 129, 255, 256, 257, 1025):
        deps = tuple((key(), tuple(key() for _ in range(draw(5)))) for _ in range(n))
        yield 'dependencies', deps, (key(), key(), 'missing') + keys
        lots = tuple((key(), 1 + draw(6)) for _ in range(n))
        orders = tuple((key(), 1 + draw(12)) for _ in range(35))
        yield 'picking', lots, orders + (('missing', 1), (key(), 1 << 150), ('missing', 2))
        words = tuple((key(), 2*i + 1) for i in range(n))
        queries = tuple((draw(n + 2), tuple(key() for _ in range(draw(7))))
                        for _ in range(45))
        yield 'transcript', words, ((max(0, n-1), (key(),)), (0, (key(), 'missing'))) + queries
    for kind in ('dependencies', 'picking', 'transcript'):
        yield kind, (), ()


def main(path):
    spec = importlib.util.spec_from_file_location('reviewed_trial', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []

    def run(payload, expected=None):
        if expected is None:
            expected = trial.direct(payload)
        else:
            exact(trial.direct(payload), expected)
        actual = competitor(payload)
        exact(actual, expected)
        exact(trial.strong(payload), expected)
        exact(trial.optimized(payload), expected)
        saved.append((payload, actual, expected))

    for payload, expected in hand_checks():
        run(payload, expected)
    for seed in (1, 2):
        for payload in trial.cases(seed).values():
            run(payload)
        for payload in extra(seed):
            run(payload)
    for payload, actual, expected in reversed(saved):
        exact(competitor(payload), expected)
        exact(actual, expected)
    print('Exact types, ordered outputs, replay and saved replies passed for', len(saved), 'jobs')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 -B check.py path/to/trial.py')
    main(sys.argv[1])

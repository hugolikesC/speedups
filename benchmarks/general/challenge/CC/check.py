"""Run with the path of the reviewed trial.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from sys import argv

from competitor import competitor


def exact(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            exact(a, b)
    else:
        assert type(expected) is int and expected in (0, 1) and got == expected


def compare(target, payload):
    expected = target.direct(payload)
    actual = competitor(payload)
    exact(actual, expected)
    exact(target.strong(payload), expected)
    exact(target.optimized(payload), expected)
    return actual, expected


def extra():
    yield 'rail', ((),), (), ()
    yield 'kits', (), (), ()
    yield 'audio', ((), ()), (), ()
    yield 'audio', ((1, 0), ((0, 1, 0),)), (1,), ()
    networks = (
        ('rail', (((0, 0),), ((1, 1), (0, 1))), (1, 2)),
        ('kits', ((0, 0, 1, 1), (2, 0, 2, 1)), (0, 3)),
        ('audio', ((1, 0, 1), ((0, 1, 0), (1, 2, 1), (2, 0, 0))), (0, 2)),
    )
    for kind, spec, watches in networks:
        actions = tuple(product(range(2), range(2), watches))
        for initial in product(range(2), repeat=2):
            for edits in product(actions, repeat=2):
                yield kind, spec, initial, edits
            # Both sides of the two-control selection threshold, plus long
            # runs, repeated assignments, limb boundaries and empty queues.
            seq = tuple((i % 2, (i // 3) % 2, watches[(i // 5) % 2])
                        for i in range(257))
            for n in (0, 1, 2, 15, 16, 29, 30, 31, 32, 33, 63, 64, 65, 257):
                yield kind, spec, initial, seq[:n]
        yield kind, spec, (1, 0) * 17, seq


def main(path):
    source = spec_from_file_location('reviewed_trial', path)
    target = module_from_spec(source)
    source.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for payload in jobs.values():
            before = repr(payload)
            saved.append(compare(target, payload))
            assert repr(payload) == before
    count = 0
    for payload in extra():
        compare(target, payload)
        count += 1
    for actual, expected in saved:
        exact(actual, expected)
    print('ok', len(saved), 'supplied jobs and', count, 'additional jobs')


if __name__ == '__main__':
    main(argv[1])

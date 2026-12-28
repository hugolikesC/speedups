"""Check a reviewed trial module and the byte-capacity implementation."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from workloads import cases, label, special


def _same(left, right):
    if type(left) is not type(right) or left != right:
        return False
    return type(left) is not tuple or all(_same(a, b) for a, b in zip(left, right))


def _simulate(job):
    # Keep only the unused portion of the current reservation.
    kind, initial, rows = job
    assert kind == 'parts'
    live = [(key, rule, 0, 0) for key, rule in initial]
    notices = []
    for i, (count, edit) in enumerate(rows):
        for pos, (key, (width, spare, page), age, pages) in enumerate(live):
            spare -= width * count
            granted = 0
            while spare < 0:
                granted += page
                spare += page
                pages += 1
            if granted:
                notices.append((i, key, (granted, spare)))
            live[pos] = key, (width, spare, page), age + count, pages
        if edit is not None:
            position, key, rule = edit
            live[position] = key, rule, 0, 0
    return tuple(notices), tuple((key, age, pages) for key, _, age, pages in live)


def _edges():
    yield 'parts', (), ((0, None), (17, None))
    yield 'parts', ((100, (1, 0, 1)),), ()
    yield 'parts', ((71, (7, 0, 3)),), ((5, (0, 18, (1, 0, 8))), (0, None))
    demo = ('parts', ((7, (3, 6, 5)), (2, (3, 6, 5))),
            ((2, None), (1, (0, 8, (2, 1, 4))), (0, None), (3, None)))
    assert _simulate(demo) == (((1, 7, (5, 2)), (1, 2, (5, 2)),
                                (3, 8, (8, 3)), (3, 2, (10, 3))),
                               ((8, 3, 2), (2, 6, 3)))
    yield demo
    initial = tuple((k, (3, 8, 8)) for k in (14, 9, 21, 8, 2, 35))
    edits = ((2, (2, 36, (5, 0, 9))), (0, (0, 37, (5, 0, 9))),
             (1, (1, 38, (7, 4, 5))), (3, (4, 39, (8, 2, 3))),
             (0, (5, 40, (1, 12, 4))), (19, None), (3, None))
    yield 'parts', initial, edits


def main(path):
    spec = spec_from_file_location('trial_under_test', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    methods = (special, trial.direct, trial.strong, trial.optimized)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in names)
    jobs = list(_edges())
    suites = (cases(1), cases(2))
    for seed, suite in enumerate(suites, 1):
        assert type(suite) is dict and tuple(suite) == ('ordinary', 'adverse')
        assert suite == cases(seed)
        for name, job in suite.items():
            assert job != suites[2-seed][name]
            jobs.append(job)
            print(seed, name, len(job[1]), 'columns', len(job[2]), 'batches',
                  len(_simulate(job)[0]), 'notices')
    saved = []
    for job in jobs:
        expected = _simulate(job)
        assert max(len(repr(job)), len(repr(expected))) < 1 << 20
        for method in methods:
            actual = method(job)
            if not _same(actual, expected):
                raise AssertionError((method.__name__, job, expected, actual))
            saved.append((actual, expected))
    assert all(_same(actual, expected) for actual, expected in saved)
    print('ok', len(jobs), 'jobs across', len(methods), 'implementations')


if __name__ == '__main__':
    main(sys.argv[1])

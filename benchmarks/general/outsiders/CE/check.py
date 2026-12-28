"""Check complete ordered timestamps against a one-pass subsequence matcher."""

import importlib.util
from random import Random
import sys

from workloads import cases, label, special


def reference(job):
    _, calls, questions = job
    result = []
    for start, plan in questions:
        times = []
        for pos in range(start, len(calls)):
            if len(times) == len(plan):
                break
            station, when = calls[pos]
            if station == plan[len(times)]:
                times.append(when)
        result.append(tuple(times) if len(times) == len(plan) else ())
    return tuple(result)


def compare(trial, job):
    expected = reference(job)
    for run in (special, trial.direct, trial.strong, trial.optimized):
        reply = run(job)
        assert type(reply) is tuple
        assert all(type(r) is tuple and all(type(t) is int for t in r)
                   for r in reply)
        assert reply == expected, (run.__name__, job, reply, expected)
    return expected


def edge_jobs():
    yield 'transcript', (), ((0, ()), (0, (0,)), (10, (12,)))
    yield 'transcript', ((1, 15),), ()
    calls = ((255, 0), (0, 2), (255, 5), (255, 7), (0, 9))
    yield 'transcript', calls, (
        (3, (255, 255)), (0, (255, 255, 255)), (1, (255, 0)),
        (4, (0,)), (5, (0,)), (1, (0, 0)), (0, ()), (0, (-1,)),
        (0, (256,)), (0, ('0',)), (2, (255, 0, 255)), (1, (255, 0)))
    yield 'transcript', (('A', 0), ('B', 1), ('A', 2), ('C', 4)), (
        (1, ('B', 'A', 'C')), (0, ('C', 'D')), (0, ('A', 'A')))
    yield 'transcript', ((-5, 3), (600, 8), (0, 10)), (
        (0, (600, 0)), (1, (-5,)), (0, (-5, 0)), (3, (600,)))


def main(path):
    spec = importlib.util.spec_from_file_location('examined_trial', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    for job in edge_jobs():
        compare(trial, job)
    previous = None
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and tuple(data) == ('ordinary', 'adverse')
        assert data == cases(seed)
        for key, job in data.items():
            kind, rows, queries = job
            assert kind == 'transcript' and len(repr(job)) < 2**20
            assert type(job) is type(rows) is type(queries) is tuple
            assert all(type(r) is tuple and len(r) == 2 and
                       type(r[0]) is type(r[1]) is int and 0 <= r[0] <= 255
                       for r in rows)
            assert all(a[1] < b[1] for a, b in zip(rows, rows[1:]))
            assert all(type(q) is tuple and type(q[0]) is int and q[0] >= 0
                       and type(q[1]) is tuple and all(type(k) is int for k in q[1])
                       for q in queries)
            if previous is not None:
                assert rows != previous[key][1] and queries != previous[key][2]
            answers = compare(trial, job)
            print(seed, key, len(rows), 'calls,', len(queries), 'requests,',
                  answers.count(()), 'unfilled')
        previous = data

        rng = Random(seed)
        for size in (1, 2, 9, 37, 109):
            calls = tuple((int(7 * rng.random()), 3*i) for i in range(size))
            searches = tuple((int((size + 3) * rng.random()),
                              tuple(int(8 * rng.random())
                                    for _ in range(int(6 * rng.random()))))
                             for _ in range(41))
            compare(trial, ('transcript', calls, searches))
    print('All ordered results matched.')


if __name__ == '__main__':
    main(sys.argv[1])

"""Check exact palette cuts against the supplied trial and small partitions."""

import importlib.util
import sys

import workloads


def validate(job):
    assert type(job) is tuple and len(job) == 3
    operation, graph, limits = job
    assert type(operation) is str and operation == 'route'
    assert type(graph) is tuple and graph and type(limits) is tuple
    assert all(type(t) is int and 0 <= t < 1 << 256 for t in limits)
    assert len(repr(job)) < 1 << 20
    n = len(graph) - 1
    for i, row in enumerate(graph):
        assert type(row) is tuple and len(row) == n - i
        previous = 2048
        for k, edge in enumerate(row):
            assert type(edge) is tuple and len(edge) == 2
            j, fee = edge
            assert type(j) is int and j == n - k
            assert type(fee) is int and 0 <= fee <= previous
            previous = fee
            if j == i + 1:
                assert fee == 0
            else:
                assert graph[i + 1][k][1] <= fee


def partitions(levels, limits):
    """Enumerate all cuts and test individual errors at the integer midpoint."""
    n = len(levels)
    if n == 0:
        return tuple((0,) for _ in limits)
    plans = []
    for mask in range(1 << (n - 1)):
        inner = tuple(i for i in range(1, n) if mask & (1 << (i - 1)))
        cuts = (0,) + inner + (n,)
        worst = 0
        for a, b in zip(cuts, cuts[1:]):
            middle = (levels[a] + levels[b - 1]) // 2
            for x in levels[a:b]:
                worst = max(worst, abs(x - middle))
        plans.append((worst, cuts))
    answers = []
    for t in limits:
        valid = [path for error, path in plans if error <= t]
        shortest = min(map(len, valid))
        answers.append(max(path for path in valid if len(path) == shortest))
    return tuple(answers)


def compare(trial, job, oracle=None):
    validate(job)
    result = trial.direct(job)
    if oracle is not None:
        assert result == oracle, (job, result, oracle)
    for fn in (trial.direct, trial.strong, trial.optimized, workloads.special):
        answer = result if fn is trial.direct else fn(job)
        assert type(answer) is tuple and len(answer) == len(job[2])
        assert all(type(path) is tuple and all(type(i) is int for i in path)
                   for path in answer)
        assert answer == result, (fn.__name__, job, answer, result)


def main(path):
    spec = importlib.util.spec_from_file_location('reviewed_trial', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)

    labels = workloads.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 2
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    previous = None
    for seed in (1, 2):
        jobs = workloads.cases(seed)
        assert type(jobs) is dict and tuple(jobs) == ('ordinary', 'adverse')
        assert jobs == workloads.cases(seed)
        for name, job in jobs.items():
            if previous is not None:
                assert job[1] != previous[name][1] and job[2] != previous[name][2]
            compare(trial, job)
            print(seed, name, len(job[1]) - 1, 'tones', len(job[2]), 'queries')
        previous = jobs

    limits = (1, 0, 1, 2, 8, 2047, 2048, (1 << 256) - 1, 4, 3, 0)
    for levels in ((), (32,), (0, 4095), (0, 2, 4), (0, 1, 2, 3),
                   (1, 5, 8, 10, 11, 35, 36, 37)):
        job = ('route', workloads._graph(levels), limits)
        compare(trial, job, partitions(levels, limits))
    compare(trial, ('route', workloads._graph((7, 8)), ()), ())
    print('All checks passed')


if __name__ == '__main__':
    main(sys.argv[1])

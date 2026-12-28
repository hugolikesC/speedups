"""Run with the path of the reviewed trial.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from workloads import cases, label, special


def verify(trial, job):
    kind, initial, edits = job
    assert kind == "stock" and type(initial) is type(edits) is tuple
    width = len(initial[0])

    def amounts(v):
        assert type(v) is tuple and len(v) == width
        assert all(type(x) is int and x >= 0 for x in v)

    for v in initial:
        amounts(v)
    length = 0
    for at, drop, added in edits:
        assert 0 <= at <= length and 0 <= drop <= length - at
        length += len(added) - drop
        for stage in added:
            for d, src, (opening, incoming, capacity) in stage:
                assert 0 <= d < len(initial)
                if src:
                    assert len(src) == 1 and 0 <= src[0] < len(initial)
                    assert opening == ()
                else:
                    amounts(opening)
                amounts(incoming)
                amounts(capacity)

    original = repr(job)
    assert len(original) < 2 ** 20
    expected = trial.direct(job)
    for evaluate in (special, trial.strong, trial.optimized, special):
        result = evaluate(job)
        assert type(result) is tuple and len(result) == len(edits)
        assert result == expected, (evaluate.__name__, job, result, expected)
        for state in result:
            assert type(state) is tuple and len(state) == len(initial)
            for row in state:
                amounts(row)
        assert len(repr(result)) < 2 ** 20
        assert repr(job) == original
    return result, expected


def edges(trial):
    zero = (0, 0, 0)
    initial = ((7, 4, 0), (1, 6, 9))
    work = ((0, (0,), ((), (0, 4, 3), (2, 2, 1))),)
    # The same active day moves from Friday to Saturday and back.
    job = ("stock", initial, ((0, 0, ((),) * 4 + (work,)),
                             (0, 0, ((),)), (0, 1, ()), (0, 5, ())))
    values, _ = verify(trial, job)
    assert tuple(v[0] for v in values) == ((5, 6, 2), (3, 4, 1), (5, 6, 2), initial[0])

    # Both sources are from the opening snapshot, and the last write wins.
    swap = ((0, (), (zero, zero, zero)), (1, (0,), ((), zero, zero)),
            (0, (1,), ((), zero, zero)))
    handover = ((0, (), (initial[0], zero, zero)), (1, (), (initial[1], zero, zero)))
    job = ("stock", initial, ((0, 0, (swap,)), (1, 0, (handover, work)),
                             (0, 0, ((),) * 7), (1, 7, ()), (1, 1, ()), (0, 2, ())))
    values, _ = verify(trial, job)
    assert values[0] == initial[::-1] and values[-1] == initial
    verify(trial, ("stock", initial, ()))


def histories(seed):
    rng = Random(seed)

    def pick(n):
        return int(n * rng.random())

    for width in (1, 3, 5):
        def numbers():
            return tuple(pick(11) for _ in range(width))

        def stage():
            commands = []
            for _ in range(pick(5)):
                src = (pick(3),) if pick(3) else ()
                commands.append((pick(3), src, (() if src else numbers(), numbers(), numbers())))
            return tuple(commands)

        initial = tuple(numbers() for _ in range(3))
        edits = [(0, 0, tuple(stage() for _ in range(12)))]
        n = 12
        for _ in range(16):
            at = pick(n + 1)
            drop = pick(min(3, n - at) + 1)
            added = tuple(stage() for _ in range(pick(4)))
            edits.append((at, drop, added))
            n += len(added) - drop
        yield "stock", initial, tuple(edits)


def check(path):
    spec = spec_from_file_location("reviewed_trial", path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    labels = label()
    assert type(labels) is tuple and len(labels) == 2
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    left, right = cases(1), cases(2)
    for seed, data in ((1, left), (2, right)):
        assert type(data) is dict and tuple(data) == ("ordinary", "adverse")
        assert data == cases(seed)
        for name, job in data.items():
            assert left[name] != right[name]
            saved.append(verify(trial, job))
            print(seed, name, len(job[2]), "edits")
        for job in histories(seed):
            verify(trial, job)
    edges(trial)
    assert all(result == expected for result, expected in saved)
    print("OK")


if __name__ == "__main__":
    check(argv[1])

"""Run with the path of the reviewed trial.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from sys import argv

from workloads import cases, label, special


def reference(job):
    _, points, initial, edits = job
    rules = list(initial)

    def frame():
        return bytes(all((x - a) ** 2 + (y - b) ** 2 <= rr
                         for a, b, rr in rules) for x, y in points)

    answers = [frame()]
    for k, rule in edits:
        rules[k] = rule
        answers.append(frame())
    return tuple(answers)


def verify(trial, job):
    before = repr(job)
    assert len(before) < 2**20
    expected = reference(job)
    assert len(repr(expected)) < 2**20
    for method in (trial.direct, trial.strong, trial.optimized, special):
        actual = method(job)
        assert type(actual) is tuple and len(actual) == 1 + len(job[3])
        assert all(type(frame) is bytes and len(frame) == len(job[1]) for frame in actual)
        assert actual == expected, (method.__name__, job, expected, actual)
        assert repr(job) == before
    return actual


def edges(trial):
    origin = (0, 0, 0)
    disk = (0, 0, 25)
    verify(trial, ('delivery', (), (), ()))
    verify(trial, ('delivery', (), (disk,), ((0, origin),)))
    points = ((-5, 0), (-5, 0), (0, 0), (0, 0), (6, 0), (3, 4),
              (-3, 4), (0, -5), (0, -6), (5, 0))
    verify(trial, ('delivery', points, (), ()))
    frames = verify(trial, ('delivery', points, (disk,),
                            ((0, origin), (0, origin), (0, disk))))
    assert frames[0] == frames[3] == bytes((1, 1, 1, 1, 0, 1, 1, 1, 0, 1))
    assert frames[1] == frames[2] == bytes((0, 0, 1, 1, 0, 0, 0, 0, 0, 0))

    # Duplicate rules, hidden failures and turns between empty and full masks.
    cover = (0, 0, 100)
    edits = ((0, cover), (1, (9, 0, 1)), (1, disk), (1, cover), (0, origin))
    verify(trial, ('delivery', points, (origin, origin), edits))
    # The point just off the horizontal diameter is outside by one unit squared.
    r = 10**10
    points = ((r, 1), (r, 0), (r, -1), (-r, 0))
    frames = verify(trial, ('delivery', points, ((0, 0, r*r),), ()))
    assert frames == (bytes((0, 1, 0, 1)),)


def main(path):
    spec = spec_from_file_location('tested_trial', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    assert type(names) is tuple and len(names) == 2 and names[0] != names[1]
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    held = []
    for seed in (1, 2):
        batch = cases(seed)
        assert type(batch) is dict and tuple(batch) == ('ordinary', 'adverse')
        assert batch == cases(seed)
        for name, job in batch.items():
            kind, points, initial, updates = job
            assert kind == 'delivery'
            assert all(type(t) is tuple for t in (job, points, initial, updates))
            assert all(0 <= k < len(initial) for k, _ in updates)
            frames = verify(trial, job)
            held.append((job, frames))
            counts = tuple(map(sum, frames))
            print(seed, name, len(points), 'centers', len(frames), 'frames',
                  min(counts), 'to', max(counts), 'eligible')
    edges(trial)
    for i in (0, 1):
        assert held[i][0] != held[i + 2][0]
    for job, old in reversed(held):
        assert old == special(job) == reference(job)
    print('ok')


if __name__ == '__main__':
    main(argv[1])

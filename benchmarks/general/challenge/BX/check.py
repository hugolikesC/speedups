"""Usage: python3 -B check.py /path/to/inspected/trial.py"""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from competitor import competitor


def verify(target, job):
    before = repr(job)
    reference = target.direct(job)
    assert type(reference) is tuple and len(reference) == len(job[3]) + 1
    assert all(type(i) is int for i in reference)
    for runner in (competitor, target.strong, target.optimized):
        got = runner(job)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == reference, (runner.__name__, job, reference, got)
    assert repr(job) == before
    return reference


def boundaries(target):
    # Nested promotions and reversals. Edits inside and outside the gaps
    # exercise both lazy rescans and conservative loss of a skip.
    changes = ((55, 10), (30, 10), (12, 10), (4, 10), (69, 12),
               (4, 0), (12, 0), (30, 0), (55, 0), (69, 0),
               (42, 10), (9, 10), (28, 10), (9, 0), (28, 0),
               (42, 0), (0, 3), (1, 3), (2, 3), (1, 4), (2, 2))
    verify(target, ('quota', 9, (0,) * 70, changes))

    # A suspended runner-up changes while hidden behind the winner.
    good, bad = (4, 10), (3, 10)
    changes = ((9, good), (2, good), (9, bad), (5, good), (2, bad),
               (5, bad), (0, good), (0, good), (0, bad))
    verify(target, ('quote', (4, 10), (bad,) * 20, changes))

    # A middle booking can create two conflicts at once, then just one.
    rooms = ((0, 8), (10, 18), (20, 25))
    reply = verify(target, ('room', 2, rooms, ((1, (9, 19)), (1, (10, 19)),
                                               (1, (10, 18)))))
    assert reply == (-1, 0, 1, -1)
    room = tuple((10 * i, 10 * i + 8) for i in range(96))
    verify(target, ('room', 2, room, ((0, (0, 9)), (0, (0, 8))) * 24))
    nested = ((8, (80, 89)), (0, (0, 9)), (0, (0, 8)), (8, (80, 88)))
    assert verify(target, ('room', 2, room, nested * 12)) == (-1,) + (8, 0, 8, -1) * 12
    falling = tuple((i, 1) for i in range(2, 66))
    assert verify(target, ('quota', 6, (2,) * 128, falling)) == (-1,) * 65


def exhaustive(target):
    # All seven-cell binary plans, with every ordered pair of reversible
    # flips. There are five overlapping starts.
    for mask in range(128):
        plan = tuple((mask >> j) & 1 for j in range(7))
        edits = []
        for i in range(7):
            for j in range(7):
                edits.extend(((i, 1 - plan[i]), (j, 1 - plan[j]),
                              (j, plan[j]), (i, plan[i])))
        verify(target, ('quota', 1, plan, tuple(edits)))
        turns = tuple((10 * i, 10 * i + 8 + x) for i, x in enumerate(plan))
        changes = tuple((i, (10 * i, 10 * i + 8 + x)) for i, x in edits)
        verify(target, ('room', 2, turns, changes))


def varied(target, seed):
    draw = Random(seed).randrange

    def offer(i):
        return draw(8), draw(11)

    def booking(i):
        start = 10 * i + draw(4)
        return start, start + 2 + draw(10)

    def load(i):
        return draw(21) - 6

    for n in (0, 1, 2, 3, 4, 6, 17, 61, 191):
        for tag, rule, item in (('quote', (5, 3), offer),
                                ('room', 1, booking), ('quota', 22, load)):
            data = tuple(item(i) for i in range(n))
            writes = []
            if n:
                for _ in range(120):
                    i = draw(n)
                    writes.append((i, item(i)))
            verify(target, (tag, rule, data, tuple(writes)))


def main(path):
    spec = spec_from_file_location('review_target', path)
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    saved = []
    for seed in (1, 2):
        jobs = target.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for name, job in jobs.items():
            expected = verify(target, job)
            saved.append((job, competitor(job), expected))
            print(seed, name, len(expected), 'ordered replies')
        varied(target, seed)
    boundaries(target)
    exhaustive(target)
    for job, old, expected in reversed(saved):
        assert old == competitor(job) == expected
    print('checks passed')


if __name__ == '__main__':
    main(argv[1])

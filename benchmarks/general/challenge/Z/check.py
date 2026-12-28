"""Run python3 -B check.py PATH_TO_TRIAL to compare complete ordered snapshots."""

from importlib.util import module_from_spec, spec_from_file_location
import sys

from competitor import competitor


def oracle(job):
    kind, rows, reads = job
    default = {'menu': (), 'tile': bytes(64), 'garage': (50, 0, 0)}[kind]
    current = {}
    wanted = {}
    out = [None] * len(reads)
    for i, (cut, slot) in enumerate(reads):
        wanted.setdefault(cut, []).append((slot, i))
    for cut in range(len(rows) + 1):
        for slot, i in wanted.get(cut, ()):
            out[i] = current.get(slot, default)
        if cut == len(rows):
            break
        slot, reset, value = rows[cut]
        old = current.get(slot, default)
        if reset:
            current[slot] = value
        elif kind == 'menu':
            current[slot] = (value,) + tuple(v for v in old if v != value)[:5]
        elif kind == 'tile':
            offset, patch = value
            canvas = bytearray(old)
            canvas[offset:offset + len(patch)] = patch
            current[slot] = bytes(canvas)
        else:
            capacity, used, refused = old
            demand = used + value
            current[slot] = (capacity, min(capacity, max(demand, 0)),
                             refused + max(demand - capacity, 0))
    return tuple(out)


def exact(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            exact(a, b)
    else:
        assert actual == expected, (actual, expected)


def extras():
    for kind, reset, edits in (
        ('menu', (6, 3, 1, 4, 8, 0), (0, 0, 2, 3, 4, 5, 6, 1, 0, 7)),
        ('garage', (4, 2, 19), (-1, 13, -17, 0, 3, 4, -1)),
        ('tile', b'z' * 64, ((0, b'abc'), (2, b'xy'), (63, b't'), (20, b''))),
    ):
        yield kind, (), ()
        yield kind, (), ((0, -1), (0, 11), (0, -1))
        rows = [(4, True, reset)]
        for i in range(200):
            rows.append((4, False, edits[i % len(edits)]))
            if i in (2, 71, 137):
                rows.append((-2, True, reset))
            if i == 132:
                rows.append((4, True, reset))
        rows = tuple(rows)
        yield kind, rows, ()
        yield kind, rows, ((len(rows), 4),)
        yield kind, rows, ((134, 4), (0, 4), (134, 4), (len(rows), -2), (1, 4))
        cuts = (0, 1, 2, 4, 5, 32, 63, 64, 65, 134, 137, 138, 139, len(rows))
        yield kind, rows, tuple((c, k) for c in reversed(cuts) for k in (4, -2, 4, 99))
        yield kind, rows, tuple((i, 4) for i in range(len(rows) + 1))
    # Six distinct commands erase old history, but six repeated ones do not.
    for distinct in range(1, 8):
        rows = ((-1, True, (9, 8, 7)),) + tuple(
            (-1, False, i % distinct) for i in range(160))
        yield 'menu', rows, ((161, -1), (3, -1), (12, -1), (161, -1), (0, -1))


def main(path):
    spec = spec_from_file_location('reviewed_trial', path)
    trial = module_from_spec(spec)
    spec.loader.exec_module(trial)
    saved = []

    def compare(job):
        expected = oracle(job)
        result = competitor(job)
        exact(result, expected)
        for method in (trial.direct, trial.strong, trial.optimized):
            exact(method(job), expected)
        saved.append((result, expected))

    for seed in (1, 2):
        jobs = trial.cases(seed)
        assert tuple(jobs) == ('first', 'second', 'third', 'adverse')
        for job in jobs.values():
            compare(job)
    for job in extras():
        compare(job)
    for result, expected in saved:
        exact(result, expected)
    print(len(saved), 'jobs and', sum(len(x) for x, _ in saved), 'snapshots passed')


if __name__ == '__main__':
    main(sys.argv[1])

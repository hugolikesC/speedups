"""Compare complete preview streams with a sequential reference and the trial."""

import importlib.util
import sys

from workloads import cases, label, special


def reference(payload):
    kind, initial, rows, requests = payload
    if kind != 'notify' or len(initial) != len(rows):
        raise AssertionError('invalid preview')
    boards = list(initial)
    result = []
    for edits, board, inks in requests:
        for i, new in edits:
            if not 0 <= i < len(boards):
                raise AssertionError('invalid assignment')
            boards[i] = new
        result.append(tuple(ref for pos, (ref, mask) in enumerate(rows)
                            if boards[pos] == board and inks & mask))
    return tuple(result)


def validate(value):
    if type(value) is tuple:
        for item in value:
            validate(item)
    elif type(value) is int:
        if value.bit_length() > 256:
            raise AssertionError('large integer')
    elif type(value) is not str or not value.isascii():
        raise AssertionError('not a plain immutable value')


def exact(actual, expected):
    if (type(actual) is not tuple or actual != expected
            or any(type(line) is not tuple or any(type(i) is not int for i in line)
                   for line in actual)):
        raise AssertionError('wrong type, content or paint order')


def edges():
    yield 'notify', (), (), ()
    yield 'notify', (), (), (((), 7, 1),)
    rows = ((22, 3), (5, 8), (17, 16), (2, 6))
    # Reassign twice, remove a board, then restore it. Include a composite mask.
    yield 'notify', (2, 2, 3, 3), rows, (
        ((), 2, 9), (((0, 7), (0, 3), (1, 3)), 2, 8),
        ((), 3, 19), (((3, 2), (0, 2)), 2, 7), ((), 3, 1))
    # Byte boundaries, missing wide target, promotion and initially wide labels.
    huge = 1 << 100
    yield 'notify', (0, 255, 0, 255), rows, (
        ((), 255, 15), ((), huge, 1), (((0, 256), (2, 256)), 256, 17),
        (((1, -7), (3, -7)), -7, 15), (((2, huge),), huge, 16))
    yield 'notify', (-10, huge, 1, huge), rows, (
        ((), huge, 63), (((0, huge),), huge, 1), ((), -10, 8))
    # Grow a board across 32 entries, shrink it again and revisit after other boards.
    labels = (7,) * 32 + tuple(range(8, 20))
    objects = tuple((300 - i, 1 << (i % 6)) for i in range(len(labels)))
    queries = (((), 7, 63), (((32, 7),), 7, 63), (((0, 8),), 7, 63))
    queries += tuple(((), key, 63) for key in range(8, 20))
    yield 'notify', labels, objects, queries + (((), 7, 63),)


def main(path):
    spec = importlib.util.spec_from_file_location('reviewed_trial', path)
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    names = label()
    if (type(names) is not tuple or len(names) != 2 or names[0] == names[1]
            or any(type(s) is not str or not s.isascii() or not 0 < len(s) <= 80 for s in names)):
        raise AssertionError('labels')
    saved = []

    def verify(payload):
        validate(payload)
        expected = reference(payload)
        for fn in (trial.direct, trial.strong, trial.optimized, special):
            reply = fn(payload)
            exact(reply, expected)
            saved.append((reply, expected))
        return sum(map(len, expected))

    prior = {}
    for seed in (1, 2):
        jobs = cases(seed)
        if tuple(jobs) != ('ordinary', 'adverse') or cases(seed) != jobs:
            raise AssertionError('case order or repeatability')
        for name, payload in jobs.items():
            if len(repr(payload)) >= 1 << 20 or prior.get(name) == payload:
                raise AssertionError('case size or seed variation')
            _, initial, rows, requests = payload
            if len({r[0] for r in rows}) != len(rows):
                raise AssertionError('duplicate object IDs')
            hits = verify(payload)
            print(seed, name, len(initial), 'objects,', len(requests), 'proofs,',
                  sum(len(e) for e, _, _ in requests), 'assignments,', hits, 'returned IDs')
        prior = jobs
    for payload in edges():
        verify(payload)
    for actual, expected in saved:
        exact(actual, expected)
    print('Passed', len(saved), 'complete answer checks and saved reply checks')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit('usage: python3 -B check.py path/to/trial.py')
    main(sys.argv[1])

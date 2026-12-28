"""Differential checks for two inspected source modules, with no timing."""

import importlib.util
from itertools import product
import sys

from improved import _fold, improved


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def scalar(job):
    kind, rows, records, batches = job
    state = list(records)
    answers = []
    for batch in ((),) + batches:
        for key, value in batch:
            state[key] = value
        if kind == 'kit':
            masses = []
            for gross, tare, units in state:
                q, r = divmod(gross - tare, units)
                masses.append(q + bool(r))
            result = tuple(sum(x * y for x, y in zip(row, masses)) for row in rows)
        elif kind == 'light':
            result = tuple(
                bytes(sum(w * rgb[c] for w, rgb in zip(row, state)) // 256
                      for row in rows)
                for c in range(3)
            )
        else:
            result = bytes(sum(state[i][0] > 2 and not state[i][1] for i in row) >= 8
                           for row in rows)
        answers.append(result)
    return tuple(answers)


def exact(result, oracle):
    if type(result) is not type(oracle):
        return False
    if type(result) is tuple:
        return len(result) == len(oracle) and all(
            exact(x, y) for x, y in zip(result, oracle)
        )
    return result == oracle


def log_cases():
    off, on = (1, False), (3, False)
    # Every enabled subset, uneven lengths and the 255-event limit.
    for count in (1, 2, 5):
        ids = bytes(range(count))
        lengths = (0, 7, 8, 15, 129, 246, 254, 255, 255, 255)
        rows = tuple((ids * 255)[j:j + n] if count > 1 else ids * n
                     for j, n in enumerate(lengths))
        toggles = tuple(tuple(enumerate(status))
                        for status in product((off, on), repeat=count))
        yield 'subsets-' + str(count), ('log', rows, (off,) * count, toggles)

    # A zero byte, a real 255 ID, and a final assignment that cancels.
    rows = (b'\xff' * 7, b'\xff' * 8, bytes(range(256)), b'\x00' * 9)
    edits = (((255, on), (0, off)), (), ((255, off), (255, on)))
    yield 'last-id', ('log', rows, (on,) + (off,) * 255, edits)
    yield 'short', ('log', (b'\0' * 7, b''), (on,), (((0, off),),))
    yield 'no-history', ('log', (b'\0' * 8, b'\0' * 300), (on,), ())
    yield 'empty-edits', ('log', (b'\0' * 8,), (on,), ((),) * 20)
    yield 'duplicate-log', ('log', (b'\0' * 8, b'\1' * 9), (off, off),
                            (((0, on), (0, off), (1, on), (0, on)), ()))
    rows = (b'', b'\0' * 300, b'', b'\1' * 7, b'\1' * 8, b'')
    yield 'long-spans', ('log', rows, (on, off),
                         (((0, off), (1, on)), ((1, on),)))

    # The number of changed categories crosses the byte capacity boundary.
    for count in (1, 30, 31, 32, 256):
        ids = bytes(range(count))
        rows = (b'', ids * 8, b'\0' * 300, ids[:1] * 7,
                ids[-1:] * 8, ids * 7, b'\0' * 6 + ids[-1:] * 2)
        edits = tuple(((i, on),) for i in range(count))
        edits += (tuple((i, off) for i in range(count)), (), ((0, on),))
        yield 'projection-' + str(count), ('log', rows, (off,) * count, edits)

    # Some windows have fixed decisions, others need changing columns.
    rows = (b'\0' * 7 + b'\x01', b'\0' * 8, b'\xfe' * 500,
            b'\x02' * 340, b'\x03' * 6 + b'\0\0', b'\xff' * 20)
    edits = tuple(((i % 4 + 1, on if i % 8 < 4 else off),) for i in range(80))
    records = (on,) + (off,) * 255
    yield 'mutable-subset', ('log', rows, records, edits)
    fixed = (b'\0' * 9 + b'\x01' * 300, b'\xff' * 600 + b'\x03' * 7)
    yield 'constant-by-bounds', ('log', fixed, records, edits)
    dense = (b'\0' * 8 + b'\1' * 8, b'\0' * 7 + b'\1' * 9, b'\2' * 16)
    yield 'one-switch', ('log', dense, records[:8],
                         tuple(((1, on if t % 2 else off),) for t in range(16)))

    # A counterexample to inferring everything from marginal bounds.
    # Half the categories are always active, but each one can change.
    records = (on, off) * 16
    rows = (bytes(range(32)) * 16,)
    edits = tuple(tuple((i, records[(i + t) % 32]) for i in range(32))
                  for t in range(1, 66))
    yield 'correlated-replacements', ('log', rows, records, edits)


def check_columns():
    # A threshold can conceal an incorrect count. Check the packed digits too.
    count = 0
    for height in (8, 9, 16, 17, 31, 64, 127, 128, 129, 254, 255):
        for k in (1, 2, 5, 9, 255):
            rows = (b'', bytes([k - 1]) * height, bytes(height),
                    bytes(i % k for i in range(height - 1)),
                    bytes((i * 17 + 4) % k for i in range(height)))
            columns = _fold(rows, tuple(map(len, rows)), k, height)
            assert len(columns) == k
            for i, column in enumerate(columns):
                assert column.to_bytes(len(rows), 'little') == bytes(r.count(i) for r in rows)
                count += 1
    print(count, 'full histogram columns verified')


def edges():
    for kind in ('kit', 'light', 'log'):
        yield kind + '-nothing', (kind, (), (), ((),))
        yield kind + '-zero-sources', (kind, (b'', b''), (), ((), ()))
    white, black = b'\xff' * 3, b'\0' * 3
    red, cyan = b'\xff\0\0', b'\0\xff\xff'
    rows = (bytes((255, 1)), bytes((1, 255)), bytes((128, 128)), bytes(2))
    edits = (((0, red),), ((0, white),), ((1, cyan),), (),
             ((0, black), (0, red), (1, white), (0, black)),
             ((1, black), (0, white)))
    yield 'rgb-boundary', ('light', rows, (white, black), edits)
    yield 'no-pixels', ('light', (), (red, cyan), edits)
    rows = (bytes([1]) * 256, bytes([255]) + bytes(255))
    yield 'static-light', ('light', rows, (black,) * 255 + (white,),
                           (((5, red),), ((5, black),), ((255, cyan),)))
    # A full carry between red and green when each channel changes direction.
    colors = (b'\xff\0\x17', b'\0\xff\x17')
    edits = (((0, colors[1]),), ((1, colors[0]),), ((1, colors[1]),), ())
    yield 'rg-borrow', ('light', (bytes((255, 1)),), colors, edits)

    unit, zero = (1, 0, 1), (44, 44, 3)
    heavy = (65536, 1, 1)
    rows = (bytes([255]) * 256, bytes(range(256)), bytes(256))
    yield 'full-kit', ('kit', rows, (heavy,) * 256, (((255, zero),), ((255, heavy),)))
    yield 'static-kit', ('kit', rows, (zero,) * 256, (((0, heavy),), ()))
    rows = (bytes((255, 255)), bytes((0, 1)), bytes((1, 0)))
    for value in (256, 257):
        large = (value, 0, 1)
        edits = (((0, large),), ((0, zero),), (), ((0, large),),
                 ((1, zero), (1, unit), (0, (21, 7, 3)), (0, zero)))
        yield 'kit-' + str(value + 1), ('kit', rows, (zero, unit), edits)
    edits = tuple(((0, unit if i % 2 else zero),) for i in range(1, 65))
    yield 'kit-restores', ('kit', (b'\xff', b'\1') * 64, (zero,), edits)
    yield from log_cases()


def describe(name, job, answers):
    kind, rows, records, batches = job
    print(name, kind, 'rows', len(rows), 'sources', len(records),
          'row bytes', sum(map(len, rows)), 'writes', sum(map(len, batches)),
          'snapshots', len(answers), 'distinct replies', len(set(answers)))
    if kind == 'log':
        print('  longest', max(map(len, rows), default=0), 'written categories',
              len({i for batch in batches for i, _ in batch}))


def main():
    if len(sys.argv) != 3:
        raise SystemExit('check.py requires trial.py and competitor.py')
    trial = load('trial', sys.argv[1])
    rival = load('competitor', sys.argv[2])
    check_columns()
    methods = (trial.direct, trial.strong, trial.optimized, rival.competitor, improved)
    jobs = [(f'{seed}-{label}', job)
            for seed in (1, 2) for label, job in trial.cases(seed).items()]
    jobs.extend(edges())
    failures = []
    snapshots = 0
    for name, job in jobs:
        want = scalar(job)
        snapshots += len(want)
        if name[0].isdigit() or name in ('mutable-subset', 'constant-by-bounds',
                                       'correlated-replacements', 'kit-restores'):
            describe(name, job, want)
        for method in methods:
            try:
                result = method(job)
                if not exact(result, want):
                    failures.append((name, method.__name__, 'reply or type differs'))
                if name == 'kit-restores' and method is improved:
                    assert all(item is result[i % 2] for i, item in enumerate(result))
                if name == 'constant-by-bounds' and method is improved:
                    assert all(item is result[0] for item in result)
            except Exception as exc:
                failures.append((name, method.__name__, type(exc).__name__, str(exc)))
    print(len(jobs), 'jobs,', snapshots, 'snapshots per method,', len(failures), 'failures')
    if failures:
        for failure in failures:
            print(failure)
        raise AssertionError('disagreement')


if __name__ == '__main__':
    main()

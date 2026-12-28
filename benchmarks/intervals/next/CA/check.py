"""Run with the inspected interval.py as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Neither the item nor the contribution supports value comparison."""
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def __setattr__(self, name, value):
        raise AssertionError('mutation')

    def __eq__(self, other):
        raise AssertionError('opaque comparison')

    def __bool__(self):
        raise AssertionError('opaque truth test')


def ordered(base, seed, n, width, states):
    draw = Random(seed).random

    def pick(m):
        return int(m * draw())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        events = []
        for i, box in enumerate(piece, offset):
            events.append((i, box.value, state))
            state = (2 * state + box.value + i + 1) % states
        return state, Box(tuple(events))

    def join(a, b):
        return Box(a.value + b.value)

    empty = Box(())
    seq = [Box(pick(10) - 4) for _ in range(n)]
    args = tuple(seq), scan, join, empty
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    saved = []

    def read(method, args, positions, state):
        log = []
        for i in positions:
            v = seq[i].value
            log.append((i, v, state))
            state = (state + state + v + i + 1) % states
        for engine in engines:
            got = getattr(engine, method)(*args)
            assert type(got) is tuple and len(got) == 2
            end, value = got
            assert type(end) is int and end == state and type(value) is Box
            assert value.value == tuple(log)
            if not log:
                assert value is empty
            saved.append((value, tuple(log)))

    def edit(batch):
        for engine in engines:
            assert engine.replace(batch) is None
        for i, obj in batch:
            seq[i] = obj

    edit(())
    read('query', (0, n), range(n), 0)
    if n:
        # Re-edit the same blocks, move both edges, then replace at a distance.
        for j in (0, 0, 1, -1, 0, 7, 7, 0):
            i = max(0, min(n - 1, n // 2 + j))
            edit(((i, Box(1)), (i, Box(pick(8))), (0, seq[0])))
            for s in range(states):
                read('query', (0, n, s), range(n), s)
                read('repeat', (i, 13, s), [i] * 13, s)
    for _ in range(110):
        s = pick(states)
        op = pick(12)
        if n and op < 3:
            edit(tuple((pick(n), Box(pick(11) - 5)) for _ in range(pick(8))))
        elif op == 3:
            for engine in engines:
                assert engine.clear() is None
        elif n and op < 7:
            i, count = pick(n), pick(90)
            read('repeat', (i, count, s), [i] * count, s)
        else:
            a, b = sorted((pick(n + 1), pick(n + 1)))
            read('query', (a, b, s), range(a, b), s)
    assert all(value.value == log for value, log in saved)


def huge(base):
    # A state cycle and an ordered prefix monoid admit an independent formula.
    def scan(piece, offset, state):
        total = 0
        prefix = []
        for i, value in enumerate(piece, offset):
            total += value * (1 + i) + state
            if len(prefix) < 5:
                prefix.append((i, state, value))
            state = (state + 1) % 7
        return state, (total, tuple(prefix))

    def join(x, y):
        return x[0] + y[0], (x[1] + y[1])[:5]

    seq = (22, -51, 7, 0)
    a = make(base, seq, scan, join, (0, ()), width=1, states=7)
    b = make(base, seq, scan, join, (0, ()), width=2, states=7)
    saved = []
    for step in range(4):
        value = -51 + step * 17
        assert a.replace(((1, value),)) is None
        if step == 2:
            assert a.clear() is None
        for count in (0, 1, 7, 127, 2**50 + 3, 2**62, 2**63 - 1):
            for s in (0, 3, 6):
                for engine, item in ((a, value), (b, -51)):
                    cycles, tail = divmod(count, 7)
                    total = 2 * item * count + 21 * cycles
                    total += sum((s + i) % 7 for i in range(tail))
                    prefix = tuple((1, (s + i) % 7, item) for i in range(min(count, 5)))
                    expected = (s + count) % 7, (total, prefix)
                    got = engine.repeat(1, count, s)
                    assert got == expected
                    saved.append((got, expected))
        assert a.query(0, 4) == scan((22, value, 7, 0), 0, 0)
    return saved


def count_work(base, candidate, pattern):
    counts = [0, 0, 0]

    def scan(piece, offset, state):
        counts[0] += len(piece)
        counts[1] += 1
        return state, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    n, width = 4096, 128
    data = [0] * n
    args = tuple(data), scan, join, 0
    view = make(base, *args, width=width) if candidate else base(*args, width=width)
    if pattern == 'cold':
        for i in range(0, n, 512):
            assert view.query(i, i + 512) == (0, 0)
        return tuple(counts)
    if pattern == 'mixed':
        lo, hi = 1030, 2050
        for revision in range(11):
            # Include edits inside the two boundary blocks but outside the query.
            edits = tuple((i, revision + 1) for i in range(0, n, width)
                          if i < lo or i >= hi) + ((hi, revision),)
            assert view.replace(edits) is None
            assert view.query(lo, hi) == (0, 0)
            assert view.repeat(1200, 255) == (0, 0)
        view.replace(((1200, 1), (1200, -4), (hi - 1, 7)))
        assert view.query(lo, hi) == (0, 3)
        assert view.repeat(1200, 255) == (0, -1020)
        return tuple(counts)
    for revision in range(11):
        if revision:
            pos = 12 if pattern == 'fixed' or (revision - 1) % 4 < 2 else 110
            edits = tuple((i + pos, revision) for i in range(0, n, width))
            for i, value in edits:
                data[i] = value
            view.replace(edits)
        assert view.query(0, n) == (0, sum(data))
    return tuple(counts)


def main(path):
    spec = spec_from_file_location('checked_interval', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    saved = huge(base)
    for seed in (1, 2):
        for n, width, states in ((0, 1, 1), (1, 1, 3), (29, 2, 3),
                                 (69, 8, 1), (137, 32, 5), (33, 80, 2)):
            ordered(base, seed, n, width, states)
    assert all(got == want for got, want in saved)
    for pattern in ('cold', 'fixed', 'moving', 'mixed'):
        print(pattern, 'positions, scans, joins')
        for candidate in (False, True):
            print('candidate' if candidate else 'base', count_work(base, candidate, pattern))
    print('Differential checks passed.')


if __name__ == '__main__':
    main(sys.argv[1])

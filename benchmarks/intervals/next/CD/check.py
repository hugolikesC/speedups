"""Differential checks and bounded scanner and join diagnostics."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Only test callbacks and the independent checker can use the contents."""
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError('inspected an opaque value')

    __eq__ = __lt__ = __bool__ = __iter__ = forbidden


def trace_test(base, seed, n, width, states):
    rng = Random(seed)
    pick = rng.randrange
    items = tuple(Box(pick(11)) for _ in range(n))
    data = list(items)
    identity = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, x in enumerate(piece, offset):
            trace.append((i, state, x.value))
            state = (3 * state + x.value + i) % states
        return state, Box(tuple(trace))

    def join(a, b):
        return Box(a.value + b.value)

    args = (items, scan, join, identity)
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    saved = []

    def compare(method, start, end, state):
        indices = range(start, end) if method == 'query' else (start,) * end
        q = state
        seq = []
        for i in indices:
            x = data[i].value
            seq.append((i, q, x))
            q = (3 * q + x + i) % states
        expected = tuple(seq)
        for engine in engines:
            answer = getattr(engine, method)(start, end, state)
            assert type(answer) is tuple and len(answer) == 2
            assert type(answer[0]) is int and type(answer[1]) is Box
            assert answer[0] == q and answer[1].value == expected
            if not seq:
                assert answer[1] is identity
        if len(saved) < 12:
            saved.append((answer, q, expected))

    def change(edits):
        for engine in engines:
            assert engine.replace(edits) is None
        for index, value in edits:
            data[index] = value

    compare('query', 0, n, 0)
    change(())
    if n:
        for index in (0, n - 1, n // 2, n // 2, 0):
            change(((index, Box(41)), (index, Box(pick(13)))))
            compare('query', 0, n, 0)
        for q in range(min(5, states)):
            for c in (0, 1, 2, 19, 4, 37):
                compare('repeat', 0, c, q)
        change(((0, Box(17)),))
        compare('repeat', 0, 37, 0)
        if n > 8 * width:
            compare('query', 1, n - 1, states - 1)
            for index in (0, width + 2, n // 2, n - 1):
                change(((index, Box(18)),))
                change(((index, Box(25)),))
                compare('query', 1, n - 1, states - 1)
    for engine in engines:
        assert engine.clear() is None
    if states == 1:
        # Activate the read table, then exercise all cuts and clipped leaves.
        for i in range(min(n, 5)):
            compare('query', i, n, 0)
        for i in range(n + 1):
            for j in range(i, n + 1):
                compare('query', i, j, 0)
    for _ in range(160):
        op = pick(10)
        if not n or op < 5:
            i = pick(n + 1)
            compare('query', i, i + pick(n - i + 1), pick(states))
        elif op < 8:
            compare('repeat', pick(n), pick(46), pick(states))
        elif op == 8:
            change(tuple((pick(n), Box(pick(13))) for _ in range(pick(9))))
        else:
            for engine in engines:
                assert engine.clear() is None
    del engines, engine
    for (actual, box), q, expected in saved:
        assert actual == q and box.value == expected


def mixed(base):
    # Transients converge onto a three-state cycle. The contribution and
    # identity can even be None, and the state also depends on the offset.
    successor = (1, 2, 3, 4, 2, 1, 5, 0)

    def scan(piece, offset, state):
        for pos, item in enumerate(piece, offset):
            state = successor[(state + item.value + pos) % 8]
        return state, None

    args = (tuple(Box(0) for _ in range(7)), scan, lambda a, b: None, None)
    a = make(base, *args, width=1, states=8)
    b = make(base, *args, width=1, states=8)
    ref = base(*args, width=1, states=8)
    saved = b.query(0, 7)
    for i in range(80):
        key = i % 7
        q = (key, (1 << 55) - i, i % 8)
        assert a.repeat(*q) == ref.repeat(*q)
        changes = ((key, Box(i % 5)), (key, Box(7 - key)))
        a.replace(changes)
        ref.replace(changes)
        assert a.repeat(*q) == ref.repeat(*q)
        assert a.query(0, 7) == ref.query(0, 7)
        assert b.query(0, 7) == saved
    assert b.clear() is None and b.query(0, 7) == saved


def diagnostic(factory):
    # Ordered bounded summary with an exact count and the first and last states.
    metrics = [0, 0, 0]

    def scan(piece, offset, state):
        metrics[0] += 1
        metrics[1] += len(piece)
        after = (state + len(piece)) % 31
        return after, (len(piece), state, (after - 1) % 31)

    def join(a, b):
        metrics[2] += 1
        if not a:
            return b
        if not b:
            return a
        return a[0] + b[0], a[1], b[2]

    run = factory((Box(0),), scan, join, (), states=31)
    maximum = (1 << 63) - 1
    expected = (maximum % 31, (maximum, 0, (maximum - 1) % 31))
    saved = run.repeat(0, maximum)
    assert saved == expected
    cold = tuple(metrics)
    # Distinct counts from a single phase, then many different phases.
    metrics[:] = [0, 0, 0]
    for count in range(29, 1, -1):
        assert run.repeat(0, count, 1) == (count + 1, (count, 1, count))
    prefix = tuple(metrics)
    metrics[:] = [0, 0, 0]
    for q in range(2, 16):
        assert run.repeat(0, 15, q) == (q + 15, (15, q, q + 14))
    adverse = tuple(metrics)
    for q in range(31):
        for count in (1, 13, 31, 77, maximum - q):
            end = (q + count) % 31
            assert run.repeat(0, count, q) == (end, (count, q, (end - 1) % 31))
    assert run.clear() is None and saved == expected

    def add_scan(piece, offset, state):
        metrics[0] += 1
        metrics[1] += len(piece)
        return state, sum(piece)

    def add(a, b):
        metrics[2] += 1
        return a + b

    n = 4096
    items = (0,) * n
    view = factory(items, add_scan, add, 0, width=64)
    metrics[:] = [0, 0, 0]
    assert view.query(0, n) == (0, 0)
    for value in (1, 2):
        view.replace(((1701, value),))
        assert view.query(0, n) == (0, value)
    sparse = tuple(metrics)
    # Stop soon after automatic read admission.
    view.clear()
    metrics[:] = [0, 0, 0]
    for start in (0, 1, 2):
        assert view.query(start, n) == (0, 2)
    short = tuple(metrics)
    view.replace(tuple((i, 1) for i in range(n)))
    assert view.query(0, n) == (0, n)
    return cold, sparse, short, prefix, adverse


def main(path):
    spec = spec_from_file_location('checked_interval', path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for config in ((1, 0, 8, 1), (2, 1, 4, 3), (1, 39, 8, 1),
                   (2, 41, 1, 1), (1, 47, 5, 7), (2, 79, 3, 13),
                   (2, 37, 3, 12), (1, 58, 8, 31)):
        trace_test(base, *config)
    mixed(base)
    print('Each entry counts scan calls, scanned positions, join calls')
    print('Cold repeat, sparse edits, short read stream, decreasing counts, mixed phases')
    print('Reference', diagnostic(base))
    print('Candidate', diagnostic(lambda *args, **kwargs: make(base, *args, **kwargs)))


if __name__ == '__main__':
    main(sys.argv[1])

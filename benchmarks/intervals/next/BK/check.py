"""Differential and callback-count checks. Pass interval.py on the command line."""

from importlib.util import module_from_spec, spec_from_file_location
from itertools import product
from random import Random
import sys

from candidate import make


class Hidden:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError('opaque object observed')

    __bool__ = __eq__ = __lt__ = __iter__ = __repr__ = forbidden


def scan_log(piece, offset, s):
    assert type(piece) is tuple and piece
    events = []
    for i, item in enumerate(piece, offset):
        label, step = item.value
        events.append((i, s, label))
        s = step[s]
    return s, Hidden(tuple(events))


def join_log(left, right):
    return Hidden(left.value + right.value)


def record(pair, expected, retained):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and type(pair[1]) is Hidden
    assert (pair[0], pair[1].value) == expected
    retained.append((pair, expected))


def mixed(base, states, width, rng):
    def item():
        return Hidden((rng.randrange(20), tuple(rng.randrange(states) for _ in range(states))))

    data = [item() for _ in range(27)]
    zero = Hidden(())
    args = (tuple(data), scan_log, join_log, zero)
    first = make(base, *args, states=states, width=width)
    other = make(base, *args, states=states, width=width)
    original = scan_log(args[0], 0, 0)
    engines = (first, base(*args, states=states, width=width))
    held = []

    def compare(indices, state, method, *params):
        events = []
        current = state
        for i in indices:
            name, edges = data[i].value
            events.append((i, current, name))
            current = edges[current]
        expected = current, tuple(events)
        for engine in engines:
            record(getattr(engine, method)(*params, state), expected, held)

    for j in range(80):
        if j % 5 == 3:
            pos = rng.randrange(len(data))
            edits = ((pos, item()), (8, data[8]), (pos, item()), (26, item()))
            for i, value in edits:
                data[i] = value
            for engine in engines:
                assert engine.replace(edits) is None
        if j % 23 == 14:
            for engine in engines:
                assert engine.clear() is None
                assert engine.replace(()) is None
        lo = rng.randrange(28)
        hi = rng.randrange(lo, 28)
        if j % 3 == 0:
            lo, hi = 0, 27
        s = rng.randrange(states)
        compare(range(lo, hi), s, 'query', lo, hi)
        i = rng.choice((0, 8, 16, 26))
        count = rng.choice((0, 1, 2, 3, 7, states - 1, states, states + 1, 141))
        compare((i,) * count, s, 'repeat', i, count)
    result = other.query(0, len(data))
    assert result[0] == original[0] and result[1].value == original[1].value
    return held


def branches(base):
    # Several tails meet a cycle away from its anchor. Other components
    # have periods one and two. Exercise count collisions in the small cache.
    edges = (1, 2, 3, 4, 2, 6, 3, 6, 8, 10, 9)
    item = Hidden(('move', edges))
    engine = make(base, (item,), scan_log, join_log, Hidden(()), states=len(edges))
    for n in (37, 1, 0, 2, 4, 11, 12, 18, 25, 32, 37):
        for start in range(len(edges)):
            state = start
            trace = []
            for _ in range(n):
                trace.append((0, state, 'move'))
                state = edges[state]
            got, result = engine.repeat(0, n, start)
            assert got == state and result.value == tuple(trace)
    assert engine.replace(((0, Hidden(('stay', tuple(range(11))))),)) is None
    assert engine.repeat(0, 37, 9)[1].value == ((0, 9, 'stay'),) * 37

    for transitions in product(range(3), repeat=3):
        token = Hidden(('a', transitions))
        obj = make(base, (token,), scan_log, join_log, Hidden(()), states=3)
        for n in (2, 31, 3, 4, 5, 6, 7, 9, 13, 17, 39):
            for start in range(3):
                state = start
                wanted = []
                for _ in range(n):
                    wanted.append((0, state, 'a'))
                    state = transitions[state]
                end, result = obj.repeat(0, n, start)
                assert (end, result.value) == (state, tuple(wanted))


def nullable(base):
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        return state, None

    empty = make(base, (), scan, join_log, None)
    assert empty.query(0, 0) == (0, None)
    assert empty.replace(()) is None and empty.clear() is None
    for states in (1, 3):
        engine = make(base, (None,) * 11, scan, lambda a, b: None, None,
                      width=2, states=states)
        for state in range(states):
            for a in range(12):
                for b in range(a, 12):
                    assert engine.query(a, b, state) == (state, None)
            assert engine.repeat(5, 2**63 - 1, state) == (state, None)


def cycle_cost(factory):
    # Each transition permutes three slots. Combining adjacent pieces
    # applies the right permutation to the result of the left one.
    calls = [0, 0]
    size = 31

    def scan(piece, offset, state):
        calls[0] += 1
        p, weight = (0, 1, 2), 0
        for _ in piece:
            q = (1, 2, 0) if state % 3 else (1, 0, 2)
            p = q[p[0]], q[p[1]], q[p[2]]
            weight += state + 1
            state = (state + 1) % size
        return state, Hidden((p, weight))

    def join(a, b):
        calls[1] += 1
        p, x = a.value
        q, y = b.value
        return Hidden(((q[p[0]], q[p[1]], q[p[2]]), x + y))

    engine = factory((0, 0, 0), scan, join, Hidden(((0, 1, 2), 0)), states=size)
    n = 2**63 - 1
    results = []
    for start in range(size):
        end, summary = engine.repeat(2, n, start)
        turns, tail = divmod(n, size)
        expected = turns * sum(range(1, size + 1)) + sum(
            1 + (start + i) % size for i in range(tail))
        assert end == (start + n) % size and summary.value[1] == expected
        results.append((end, summary.value))
        if start == 0:
            cold = tuple(calls)
    return results, (cold, tuple(calls))


def array_cost(factory):
    calls = [0, 0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        calls[1] += len(piece)
        return state, sum(piece)

    def join(a, b):
        calls[2] += 1
        return a + b

    data = tuple(range(512))
    engine = factory(data, scan, join, 0, width=8)
    assert engine.query(0, 512) == (0, sum(data))
    cold = tuple(calls)
    calls[:] = (0, 0, 0)
    engine.replace(((91, -1), (91, 999)))
    assert engine.query(0, 512) == (0, sum(data) - 91 + 999)
    return cold, tuple(calls)


def main(path):
    spec = spec_from_file_location('checked_interval', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    saved = []
    for seed in (1, 2):
        rng = Random(seed)
        for states, width in ((1, 1), (1, 4), (2, 3), (7, 8), (128, 5), (129, 2)):
            saved.extend(mixed(base, states, width, rng))
    branches(base)
    nullable(base)
    candidate = lambda *args, **options: make(base, *args, **options)
    old, a = cycle_cost(base)
    new, b = cycle_cost(candidate)
    assert old == new
    print('cycle (scans, joins) first and all starts, reference', a, 'candidate', b)
    print('array (scans, items, joins) cold and edited')
    print('reference', array_cost(base), 'candidate', array_cost(candidate))
    assert all((s, value.value) == expected for (s, value), expected in saved)
    print(len(saved), 'retained results and all edge checks passed')


if __name__ == '__main__':
    main(sys.argv[1])

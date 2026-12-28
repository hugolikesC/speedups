"""Differential tests with opaque values and ordered affine composition."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class _Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def __setattr__(self, *args):
        raise AssertionError('immutable')

    def __eq__(self, other):
        raise AssertionError('opaque comparison')

    def __bool__(self):
        raise AssertionError('opaque truth test')


def _compose(left, right):
    a, b = left
    c, d = right
    return c*a % 1009, (c*b+d) % 1009


def _one(x, pos, s, states):
    weight = x.value + pos
    return (s * 2 + weight) % states, (2 + (weight % 7), (s - weight) % 1009)


def _walk(data, origin, state, states):
    acc = (1, 0)
    for i, item in enumerate(data, origin):
        state, piece = _one(item, i, state, states)
        acc = _compose(acc, piece)
    return state, acc


def _power(x, i, state, count, states):
    # Independent reference. Square the complete transformation on all states.
    transitions = [_one(x, i, s, states) for s in range(states)]
    result = (1, 0)
    while count:
        if count & 1:
            state, part = transitions[state]
            result = _compose(result, part)
        count >>= 1
        if count:
            transitions = [(transitions[t][0], _compose(v, transitions[t][1]))
                           for t, v in transitions]
    return state, result


def _equal(pair, expected):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is _Opaque and (pair[0], pair[1].value) == expected


def _test(base, seed, width, states):
    rng = Random(seed)
    data = [_Opaque(rng.randrange(23)) for _ in range(37)]
    identity = _Opaque((1, 0))

    def scan(piece, start, state):
        assert type(piece) is tuple and piece and type(start) is int
        dest, value = _walk(piece, start, state, states)
        return dest, _Opaque(value)

    def join(left, right):
        return _Opaque(_compose(left.value, right.value))

    args = tuple(data), scan, join, identity
    old = base(*args, width=width, states=states)
    new = make(base, *args, width=width, states=states)
    other = make(base, *args, width=width, states=states)
    unchanged = _walk(data, 0, 0, states)
    saved_first = new.query(0, len(data))
    saved = []
    n = len(data)
    for lo in range(n + 1):
        for hi in range(lo, n + 1):
            s = rng.randrange(states)
            expected = _walk(data[lo:hi], lo, s, states)
            _equal(new.query(lo, hi, s), expected)
            _equal(old.query(lo, hi, s), expected)
    for step in range(240):
        s = rng.randrange(states)
        if step % 11 == 0:
            pos = rng.randrange(n)
            edits = ((pos, _Opaque(17)), (pos, _Opaque(5)), (3, data[3]))
            if step % 33 == 0:
                edits += tuple((i, _Opaque(i+step)) for i in range(0, n, 2))
            for i, x in edits:
                data[i] = x
            for engine in (new, old):
                assert engine.replace(edits) is None
                assert engine.replace(()) is None
        if step % 59 == 58:
            assert new.clear() is None and old.clear() is None
        if step % 2:
            i = rng.randrange(5)
            count = rng.choice((0, 1, 2, 5, states, 91, (1 << 63) - 1))
            expected = _power(data[i], i, s, count, states)
            a = new.repeat(i, count, s)
            b = old.repeat(i, count, s)
        else:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            if step % 4 == 0:
                lo, hi = 0, n
            expected = _walk(data[lo:hi], lo, s, states)
            a, b = new.query(lo, hi, s), old.query(lo, hi, s)
        _equal(a, expected)
        _equal(b, expected)
        if step % 9 == 0:
            saved.append((a, expected))
    for edits in (((i, _Opaque(33+j)),) for i in (0, 17, 36) for j in range(4)):
        i, x = edits[0]
        data[i] = x
        new.replace(edits)
        _equal(new.query(0, n), _walk(data, 0, 0, states))
        _equal(new.repeat(i, 127), _power(x, i, 0, 127, states))
        _equal(other.query(0, n), unchanged)
    del new, old, engine, other
    _equal(saved_first, unchanged)
    for pair, expected in saved:
        _equal(pair, expected)


def _diagnostic(base, candidate, name):
    counts = [0, 0]
    states = {'crossing': 1, 'edits': 1, 'cycle': 37, 'one-lap': 128}[name]

    def scan(piece, offset, s):
        counts[0] += len(piece)
        return (s + len(piece)) % states, len(piece)

    def join(x, y):
        counts[1] += 1
        return x + y

    args = (None,) * 512, scan, join, 0
    view = (make(base, *args, width=4, states=states) if candidate else
            base(*args, width=4, states=states))
    if name == 'crossing':
        for i in range(64):
            assert view.query(4*i, 4*(65+i)) == (0, 260)
    elif name == 'edits':
        assert view.query(0, 512) == (0, 512)
        for i in range(24):
            view.replace(((173, _Opaque(i)),))
            assert view.query(0, 512) == (0, 512)
    else:
        count = (1 << 56) - 1 if name == 'cycle' else states
        assert view.repeat(0, count) == (count % states, count)
    return tuple(counts)


def main(path):
    spec = spec_from_file_location('interval_under_test', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for w, s in ((1, 1), (4, 1), (5, 3), (2, 11), (64, 2)):
            _test(base, seed, w, s)
    empty = make(base, (), lambda piece, offset, s: (s, None), lambda a, b: None, None)
    assert empty.query(0, 0) == (0, None)
    for case in ('crossing', 'edits', 'cycle', 'one-lap'):
        print(case, 'positions and joins', 'original', _diagnostic(base, False, case),
              'candidate', _diagnostic(base, True, case))
    print('ok')


if __name__ == '__main__':
    main(sys.argv[1])

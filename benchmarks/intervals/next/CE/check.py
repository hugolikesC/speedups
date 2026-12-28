"""Differential checks and callback accounting. Pass interval.py as argv[1]."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    """Only application callbacks know the contents of these immutable values."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected or changed")

    __bool__ = __eq__ = __lt__ = __setattr__ = forbidden


def _scan(items, start, q, states):
    assert type(items) is tuple and items
    events = []
    for offset, item in enumerate(items, start):
        events.append((offset, item.value, q))
        q = (3 * q + item.value + offset) % states
    return q, Box(tuple(events))


def _join(a, b):
    return Box(a.value + b.value)


def _expected(data, positions, q, states):
    events = []
    for i in positions:
        x = data[i].value
        events.append((i, x, q))
        q = (3 * q + x + i) % states
    return q, tuple(events)


def _verify(pair, expected):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Box and type(pair[1].value) is tuple
    assert (pair[0], pair[1].value) == expected


def _mixed(base, seed, width, states):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    def scan(items, start, q):
        return _scan(items, start, q, states)

    n = 103
    data = [Box(pick(30) - 15) for _ in range(n)]
    initial = tuple(data)
    identity = Box(())
    args = initial, scan, _join, identity
    ref = base(*args, width=width, states=states)
    engine = make(base, *args, width=width, states=states)
    saved = []

    def compare(method, args, expected):
        got = getattr(engine, method)(*args)
        _verify(got, expected)
        _verify(getattr(ref, method)(*args), expected)
        if not expected[1]:
            assert got[1] is identity
        if len(saved) < 30 or not pick(25):
            saved.append((got, expected))

    for step in range(360):
        q = pick(states)
        if step and step % 79 == 0:
            assert engine.clear() is ref.clear() is None
        elif step % 17 == 5:
            i = pick(n)
            edits = ((i, Box(999)), (i, Box(-step)), (0, data[0]))
            if step % 3 == 2:
                edits += tuple((j, Box(j - 12)) for j in range(0, n, width))
            assert engine.replace(edits) is ref.replace(edits) is None
            for j, value in edits:
                data[j] = value
        elif step % 5 == 1:
            i, count = pick(n), pick(35)
            compare("repeat", (i, count, q), _expected(data, (i,) * count, q, states))
        else:
            if step % 7 == 0:
                lo, hi = 0, n
            elif step % 4 == 0:
                lo, hi = pick(10), n - pick(9)
            else:
                lo = pick(n + 1)
                hi = lo + pick(n + 1 - lo)
            result = _expected(data, range(lo, hi), q, states)
            compare("query", (lo, hi, q), result)
            if not step % 9:
                compare("query", (lo, hi, q), result)
    assert engine.replace(()) is None
    assert engine.clear() is None
    del ref, engine
    for got, expected in saved:
        _verify(got, expected)


def _huge(base):
    def scan(chunk, offset, state):
        assert len(chunk) == 1 and offset in (0, 1)
        return (state + 1) % 5, (offset + 1) * chunk[0] - state

    args = ((2, 9), scan, int.__add__, 0)
    a = make(base, *args, states=5)
    b = base(*args, states=5)
    for index, value in ((1, 9), (0, 2), (1, -11)):
        if value < 0:
            changes = ((index, 45), (index, value))
            assert a.replace(changes) is b.replace(changes) is None
        for count in (0, 1, 2, 31, 1 << 60, (1 << 63) - 1):
            cycles, rest = divmod(count, 5)
            for state in range(5):
                penalty = 10 * cycles + sum((state + j) % 5 for j in range(rest))
                expected = (state + count) % 5, (index + 1) * value * count - penalty
                got = a.repeat(index, count, state)
                assert type(got) is tuple and all(type(x) is int for x in got)
                assert got == expected == b.repeat(index, count, state)


def _boundaries(base):
    def scan(piece, start, state):
        return _scan(piece, start, state, 4)

    data = [Box(i % 5) for i in range(37)]
    identity = Box(())
    a = make(base, tuple(data), scan, _join, identity, states=4, width=3)
    b = base(tuple(data), scan, _join, identity, states=4, width=3)
    for edits in ((), ((36, Box(9)),), ((12, Box(20)), (12, Box(-1))),
                  ((0, Box(15)), (18, Box(100))), ((36, Box(-10)),)):
        assert a.replace(edits) is b.replace(edits) is None
        for i, item in edits:
            data[i] = item
        for q in range(4):
            for lo, hi in ((1, 21), (2, 20), (1, 21), (0, 37), (6, 37), (11, 37),
                           (12, 19), (12, 29), (36, 37), (37, 37)):
                want = _expected(data, range(lo, hi), q, 4)
                _verify(a.query(lo, hi, q), want)
                _verify(b.query(lo, hi, q), want)
            for i in (0, 12, 18, 36):
                want = _expected(data, (i,) * 31, q, 4)
                _verify(a.repeat(i, 31, q), want)
                _verify(b.repeat(i, 31, q), want)
    assert a.clear() is None
    for lo in range(38):
        for hi in range(lo, 38):
            q = (lo + hi) % 4
            _verify(a.query(lo, hi, q), _expected(data, range(lo, hi), q, 4))


def _traffic(base, factory, windows, edits):
    # Instrument callback boundaries only. Arithmetic results ignore counts.
    counts = [0, 0, 0]

    def scan(piece, offset, q):
        counts[0] += len(piece)
        counts[1] += 1
        return q, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    data = list(range(8192))
    engine = factory(base, tuple(data), scan, join, 0, width=32)
    for i, (lo, hi) in enumerate(windows):
        if i and edits:
            pos = edits(i)
            data[pos] = -i
            assert engine.replace(((pos, -i),)) is None
        assert engine.query(lo, hi) == (0, sum(data[lo:hi]))
    return tuple(counts)


def _diagnose(base):
    def original(cls, *args, **kw):
        return cls(*args, **kw)

    print("Scenario, queries, original then candidate (positions, scans, joins)")
    for name, spans, edit in (
        ("disjoint", [(i, i + 256) for i in range(0, 8192, 256)], None),
        ("extend", [(19, 3100 + i) for i in range(96)], None),
        ("slide", [(i, i + 3072) for i in range(11, 299, 3)], None),
        ("varied", [(i * 131 % 3200, 5000 + i * 73 % 3000) for i in range(96)], None),
        ("outside edits", [(39, 2761)] * 64, lambda i: 6200 + i),
        ("hot edits", [(0, 8192)] * 64, lambda i: 4300 + i % 8),
        ("scattered edits", [(0, 8192)] * 64, lambda i: i * 811 % 8192),
    ):
        print(name, len(spans), _traffic(base, original, spans, edit),
              _traffic(base, make, spans, edit))


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    original = module_from_spec(spec)
    spec.loader.exec_module(original)
    base = original.Interval
    for seed in (1, 2):
        for width, states in ((1, 1), (7, 5), (16, 1), (32, 5), (150, 3)):
            _mixed(base, seed, width, states)
    empty = make(base, (), lambda p, i, q: (q, sum(p)), int.__add__, 0)
    assert empty.query(0, 0) == (0, 0)
    _boundaries(base)
    _huge(base)
    _diagnose(base)
    print("Checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])

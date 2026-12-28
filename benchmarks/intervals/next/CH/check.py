"""Differential checks. Pass the trusted interval.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("payload",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "payload", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected or changed")

    __setattr__ = __eq__ = __lt__ = __repr__ = __bool__ = forbidden


def _trace(base, n, width, states, seed):
    rng = Random(seed)
    data = [Opaque(rng.randrange(7)) for _ in range(n)]

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        values = []
        for i, item in enumerate(piece, offset):
            values.append((i, state, item.payload))
            state = (3 * state + item.payload + i) % states
        return state, Opaque(tuple(values))

    def join(a, b):
        return Opaque(a.payload + b.payload)

    unit = Opaque(())
    left = make(base, tuple(data), scan, join, unit, width=width, states=states)
    right = base(tuple(data), scan, join, unit, width=width, states=states)
    saved = []

    def verify(pair, state, positions):
        expected = []
        for i in positions:
            code = data[i].payload
            expected.append((i, state, code))
            state = (state * 3 + code + i) % states
        assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
        assert pair[0] == state and type(pair[1]) is Opaque
        assert type(pair[1].payload) is tuple and pair[1].payload == tuple(expected)
        if not expected:
            assert pair[1] is unit
        saved.append((pair, state, tuple(expected)))

    def query(a, b, s=0):
        for engine in (left, right):
            verify(engine.query(a, b, s), s, range(a, b))

    def repeat(i, count, s):
        for engine in (left, right):
            verify(engine.repeat(i, count, s), s, (i,) * count)

    def update(edits):
        for engine in (left, right):
            assert engine.replace(edits) is None
        for i, value in edits:
            data[i] = value

    query(0, n)
    update(())
    if not n:
        return
    # Exercise the static split tables before any replacement.
    for j in range(min(n, 60)):
        query(j, n - j // 2 if j <= n // 2 else n)
    repeat(0, 43, 0)
    update(((0, Opaque(8)), (0, Opaque(4)), (n - 1, data[-1])))
    repeat(0, 43, 0)
    query(0, n)
    for j in range(95):
        if j in (41, 73):
            assert left.clear() is right.clear() is None
        if j % 5 == 0:
            size = n if j == 50 else rng.randrange(5)
            update(tuple((rng.randrange(n), Opaque(rng.randrange(9))) for _ in range(size)))
        a = rng.randrange(n + 1)
        b = rng.randrange(a, n + 1)
        state = rng.randrange(states)
        query(a, b, state)
        query(0, n, state)
        repeat(j % min(n, 3), rng.randrange(52), state)
    assert left.clear() is None
    for (end, obj), expected, values in saved:
        assert end == expected and obj.payload == values


def _huge(factory):
    calls = [0, 0]

    def scan(piece, offset, state):
        assert len(piece) == 1 and offset == 0
        calls[0] += 1
        return (state + 1) % 31, (1, state - 9, 0)

    def join(x, y):
        calls[1] += 1
        a, b, c = x
        d, e, f = y
        return a + d, b + e, c + f + a * e

    engine = factory((None,), scan, join, (0, 0, 0), states=31)
    for start, n in ((0, 2**63 - 1), (13, 10**13), (4, 1), (3, 22),
                     (29, 33), (3, 28), (7, 1234567), (13, 10**13)):
        vals = [(start + i) % 31 - 9 for i in range(31)]
        turns, tail = divmod(n, 31)
        total = turns * sum(vals) + sum(vals[:tail])
        moment = turns * sum(i * v for i, v in enumerate(vals))
        moment += turns * (turns - 1) // 2 * 31 * sum(vals)
        moment += sum((turns * 31 + i) * v for i, v in enumerate(vals[:tail]))
        assert engine.repeat(0, n, start) == ((start + n) % 31, (n, total, moment))
    return calls


def _ranges(factory, states, cold=0):
    calls = [0, 0]
    n = 4099
    items = tuple(range(n))

    def scan(piece, offset, state):
        calls[0] += len(piece)
        return (state + len(piece)) % states, sum(piece)

    def join(a, b):
        calls[1] += 1
        return a + b

    obj = factory(items, scan, join, 0, width=64, states=states)
    spans = ((0, n), (1024, n - 1), (0, 1026), (334, 3911))[:cold] if cold else (
        ((17 * j) % 1024, n - (13 * j) % 1200) for j in range(90))
    for a, b in spans:
        assert obj.query(a, b) == ((b - a) % states, (a + b - 1) * (b - a) // 2)
    return calls


def _branches(base):
    # Several paths lead to different phases of a single cycle.
    nexts = (1, 2, 3, 4, 5, 3, 2, 6, 5, 9)

    def scan(piece, offset, state):
        assert len(piece) == 1 and offset == 0
        return nexts[state], bytes([state])

    obj = make(base, (Opaque(1),), scan, bytes.__add__, b"", states=len(nexts))
    for start in range(len(nexts)):
        for n in (2, 11, 9, 4, 3, 0, 71, 1, 2):
            steps = []
            state = start
            for _ in range(n):
                steps.append(state)
                state = nexts[state]
            assert obj.repeat(0, n, start) == (state, bytes(steps))


def _edits(factory):
    calls = [0, 0]

    def scan(piece, offset, state):
        calls[0] += len(piece)
        return state, (max(piece),)

    def join(a, b):
        calls[1] += 1
        return a if not b or (a and a > b) else b

    obj = factory(tuple(range(4096)), scan, join, (), width=64)
    assert obj.query(0, 4096) == (0, (4095,))
    for j in range(80):
        obj.replace((((j * 97) % 4095, -j - 1),))
        assert obj.query(0, 4096) == (0, (4095,))
    return calls


def _limits(base):
    # No contribution sentinel or object comparison is needed.
    obj = make(base, (None,) * 600, lambda p, i, s: (s, None),
               lambda a, b: None, None, width=8)
    for i in range(600):
        assert obj.query(i, 600) == (0, None)
        assert obj.repeat(i, 7) == (0, None)
    for n in range(600):
        assert obj.repeat(5, n) == (0, None)
    assert obj.replace(((3, Opaque(0)),)) is None
    assert obj.query(0, 600) == (0, None)

    a, b = (make(base, (1, 2), lambda p, i, s: (s, sum(p)), int.__add__, 0)
            for _ in range(2))
    old = a.repeat(1, 2**63 - 1)
    a.replace(((1, 3), (1, 4)))
    assert a.repeat(1, 2**63 - 1) == (0, 4 * (2**63 - 1))
    assert b.repeat(1, 2**63 - 1) == old == (0, 2 * (2**63 - 1))

    raw = tuple(range(239))
    obj = make(base, raw, lambda p, i, s: (s, bytes(p)), bytes.__add__, b"", width=8)
    for offset in (0, 5, 2):
        for lo in range(offset, len(raw), 8):
            for hi in range(lo, len(raw) + 1, 8):
                assert obj.query(lo, hi) == (0, bytes(raw[lo:hi]))


def main(path):
    spec = spec_from_file_location("checked_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval

    def new(*args, **kwargs):
        return make(base, *args, **kwargs)

    for seed in (1, 2):
        for n, width in ((0, 1), (1, 3), (37, 8), (129, 1), (267, 19)):
            for states in (1, 7):
                _trace(base, n, width, states, seed)
    _limits(base)
    _branches(base)
    print("Scanner items and joins in order, original then candidate")
    print("Long repeats", _huge(base), _huge(new))
    print("Overlapping spans", _ranges(base, 1), _ranges(new, 1))
    print("Sparse edits", _edits(base), _edits(new))
    for count in (2, 3, 4):
        print("Cold spans", count, _ranges(base, 1, count), _ranges(new, 1, count))
    print("Stateful spans", _ranges(base, 3), _ranges(new, 3))
    print("All checks passed.")


if __name__ == "__main__":
    main(argv[1])

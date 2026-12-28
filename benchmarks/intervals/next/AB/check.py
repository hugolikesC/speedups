"""Run python3 -B check.py path/to/interval.py against the trusted class."""

import importlib.util
from random import Random
import sys

from candidate import make


def load(path):
    spec = importlib.util.spec_from_file_location("reference_interval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Interval


class Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __new__(cls, payload):
        return tuple.__new__(cls, (payload,))

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = forbidden
    __bool__ = __getitem__ = __iter__ = __repr__ = forbidden


def unpack(value):
    return tuple.__getitem__(value, 0)


def record(piece, offset, state, states):
    assert type(piece) is tuple and len(piece)
    events = []
    for pos, item in enumerate(piece, offset):
        x = unpack(item)
        events.append((pos, state, type(x), x))
        state = (3 * state + pos + 2 * x + 1) % states
    return state, Box(tuple(events))


def concatenate(a, b):
    return Box(unpack(a) + unpack(b))


def differential(base, states, width, seed):
    rng = Random(seed)
    n = 193
    data = [Box(rng.randrange(20)) for _ in range(n)]
    saved = []
    identity = Box(())

    def scan(piece, offset, state):
        return record(piece, offset, state, states)

    args = (tuple(data), scan, concatenate, identity)
    index = make(base, *args, width=width, states=states)
    control = base(*args, width=width, states=states)

    def compare(positions, q, op, *arguments):
        initial = q
        expected = []
        for i in positions:
            value = unpack(data[i])
            expected.append((i, q, type(value), value))
            q = (q * 3 + value * 2 + i + 1) % states
        for engine in (control, index):
            reply = getattr(engine, op)(*arguments, initial)
            assert type(reply) is tuple and type(reply[0]) is int and reply[0] == q
            assert type(reply[1]) is Box and unpack(reply[1]) == tuple(expected)
            if not expected:
                assert reply[1] is identity
        if rng.randrange(19) == 0:
            saved.append((reply, q, tuple(expected)))

    def edit(pairs):
        for engine in (index, control):
            assert engine.replace(pairs) is None
        for pos, value in pairs:
            data[pos] = value

    for q in range(states):
        for i in range(8):
            for j in range(i, 9):
                compare(range(i, j), q, "query", i, j)
        compare((), q, "query", n, n)
        compare((), q, "repeat", 0, 0)
    for i in range(64):
        left = rng.randrange(48)
        right = n - rng.randrange(48)
        compare(range(left, right), i % states, "query", left, right)
    # Sparse updates throughout a nonaligned slice, including outside it.
    for pos in range(n):
        edit(((pos, Box(True)), (pos, Box(pos % 7)), (pos, Box(False))))
        compare(range(5, 186), 0, "query", 5, 186)
    for t in range(180):
        if t % 13 == 0:
            edit(tuple((rng.randrange(n), Box(rng.randrange(30)))
                       for _ in range(rng.randrange(29))))
        if t % 47 == 0:
            assert index.clear() is control.clear() is None
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        q = rng.randrange(states)
        compare(range(a, b), q, "query", a, b)
        i, count = rng.randrange(n), rng.randrange(36)
        compare([i] * count, q, "repeat", i, count)
        if t % 9 == 0:
            edit(((i, data[i]), (i, Box(-9))))
            compare([i] * count, q, "repeat", i, count)
    assert index.replace(()) is None
    del index, control
    for answer, end, text in saved:
        assert answer[0] == end and unpack(answer[1]) == text


def huge(base):
    steps = joins = 0

    def scan(piece, offset, q):
        nonlocal steps
        total = 0
        for i, x in enumerate(piece, offset):
            steps += 1
            total += (q + 1) * (i + 1) * x
            q = (q + 1) % 5
        return q, total

    def add(left, right):
        nonlocal joins
        joins += 1
        return left + right

    engine = make(base, (2, -3), scan, add, 0, states=5)
    count = (1 << 63) - 1
    for x in (-3, 7):
        if x == 7:
            engine.replace(((1, x),))
        cycles, tail = divmod(count, 5)
        expected = ((3 + count) % 5, 2 * x * (15 * cycles + sum((3 + i) % 5 + 1
                                                               for i in range(tail))))
        steps = joins = 0
        assert engine.repeat(1, count, 3) == expected
        assert steps <= 5 and joins <= 63 * 6
        print("huge repetition", steps, "single steps", joins, "joins")
        assert engine.repeat(1, count, 3) == expected


def nullable(base):
    def scan(piece, offset, q):
        assert type(piece) is tuple and len(piece)
        return q, None

    def join(a, b):
        assert a is None and b is None
        return None

    a = make(base, (), scan, join, None, width=1)
    assert a.query(0, 0) == (0, None)
    b = make(base, (None,) * 150, scan, join, None, width=2)
    for i in range(28):
        assert b.query(i, i + 100) == (0, None)
    assert b.repeat(0, 2**50) == (0, None)
    b.replace(((80, Box(0)),))
    assert b.query(27, 127) == (0, None)


def diagnose(base, name, intervals):
    data = tuple(range(8192))
    print(name, len(intervals), "queries, direct items", sum(b - a for a, b in intervals))
    for variant in ("original", "candidate"):
        reads = calls = joins = 0

        def scan(piece, offset, q):
            nonlocal reads, calls
            reads += len(piece)
            calls += 1
            return q, sum(piece)

        def join(x, y):
            nonlocal joins
            joins += 1
            return x + y

        args = data, scan, join, 0
        engine = (base(*args, width=64) if variant == "original"
                  else make(base, *args, width=64))
        for a, b in intervals:
            assert engine.query(a, b) == (0, (b - a) * (a + b - 1) // 2)
        print(variant, reads, "items", calls, "scans", joins, "joins")


def main(base):
    for states in (1, 4):
        for width in (1, 9, 17):
            differential(base, states, width, 1 if width == 1 else 2)
    # Cross the bounded memo limit without assuming that any key is resident.
    values = tuple(range(129))
    idx = make(base, values, lambda p, i, q: (q, p), lambda a, b: a + b, (), width=4)
    for left in range(32):
        for right in range(64, 130):
            assert idx.query(left, right) == (0, values[left:right])
    huge(base)
    nullable(base)
    rng = Random(2)
    nearby = [(100 + 7*i, 4300 + 7*i + i % 13) for i in range(96)]
    broad = [tuple(sorted((rng.randrange(8193), rng.randrange(8193)))) for _ in range(128)]
    diagnose(base, "nearby", nearby)
    diagnose(base, "dispersed", broad)
    diagnose(base, "inward trim", [(0, 8000), (64, 7936)])
    diagnose(base, "stop after admission", [(0, 7000), (700, 7700)])
    diagnose(base, "near-constant endpoints", [(i % 40, 8000 - i // 40) for i in range(120)])
    print("All checks passed")


if __name__ == "__main__":
    main(load(sys.argv[1]))

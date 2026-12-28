"""Differential tests and deterministic work counts for a supplied Interval."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError("the engine inspected an opaque value")

    __eq__ = __lt__ = __bool__ = __len__ = __iter__ = __getitem__ = forbidden


def traces(base, states, seed):
    rng = Random(seed)
    cells = [Opaque(rng.randrange(13)) for _ in range(103)]
    empty = Opaque(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        output = []
        for i, item in enumerate(piece, offset):
            v = item.value
            output.append((i, q, v))
            q = (q * (v + 1) + v + i) % states
        return q, Opaque(tuple(output))

    def join(a, b):
        return Opaque(a.value + b.value)

    args = tuple(cells), scan, join, empty
    a = make(base, *args, width=5, states=states)
    b = base(*args, width=5, states=states)
    untouched = make(base, *args, width=5, states=states)
    original = untouched.query(0, 103)[1].value
    saved = []

    def verify(reply, expected):
        assert type(reply) is tuple and len(reply) == 2
        assert type(reply[0]) is int and type(reply[1]) is Opaque
        assert (reply[0], reply[1].value) == expected
        if not expected[1]:
            assert reply[1] is empty

    def compare(kind, x, y, start=0):
        indexes = range(x, y) if kind == "query" else [x] * y
        state, steps = start, []
        for index in indexes:
            value = cells[index].value
            steps.append((index, state, value))
            state = ((state + 1) * value + state + index) % states
        expected = state, tuple(steps)
        for obj in (a, b):
            answer = getattr(obj, kind)(x, y, start)
            verify(answer, expected)
            saved.append((answer, expected))

    def change(edits):
        assert a.replace(edits) is b.replace(edits) is None
        for i, item in edits:
            cells[i] = item

    compare("query", 103, 103)
    compare("repeat", 0, 0)
    change(())
    for i in range(64):
        compare("query", 3, 102)
        change(((i, Opaque(i)), (i, Opaque(0)), (101, cells[101])))
    for t in range(180):
        q = rng.randrange(states)
        lo, hi = sorted((rng.randrange(104), rng.randrange(104)))
        compare("query", lo, hi, q)
        compare("repeat", rng.randrange(6), rng.randrange(100), q)
        if t % 9 == 0:
            change(tuple((rng.randrange(103), Opaque(rng.randrange(17)))
                         for _ in range(rng.randrange(24))))
        if t % 37 == 0:
            assert a.clear() is b.clear() is None
    compare("query", 0, 103, states - 1)
    compare("repeat", 1, 83)
    change(((1, Opaque(5)), (1, Opaque(9))))
    compare("repeat", 1, 83)
    assert untouched.query(0, 103)[1].value == original
    del a, b
    for reply, expected in saved:
        verify(reply, expected)


def large(base):
    # Order matters for affine function composition, even on a cycle.
    states = 11
    unit = (1, 0)

    def join(left, right):
        a, b = left
        u, v = right
        return (u * a) % 101, (u * b + v) % 101

    def hop(x, i, q):
        nxt = (q + 1) % states if x == 0 else (q * x + i + 2) % 7
        return nxt, (q + 2, x + i)

    def scan(piece, offset, q):
        total = unit
        for i, x in enumerate(piece, offset):
            q, value = hop(x, i, q)
            total = join(total, value)
        return q, total

    data = (0, 3, 2, 7)
    obj = make(base, data, scan, join, unit, states=states)
    for i, x in enumerate(data):
        # Independent oracle doubles the transition on all input states.
        jumps = [[hop(x, i, q) for q in range(states)]]
        for _ in range(62):
            last = jumps[-1]
            jumps.append([(last[t][0], join(v, last[t][1])) for t, v in last])
        for q in range(states):
            for count in ((1 << 63) - 1, 10**12 + q, 10**12 + q + 7,
                          64, 16, 7, 5, 4, 3, 2, 1, 0):
                end, total = q, unit
                for bit, jump in enumerate(jumps):
                    if count & (1 << bit):
                        end, value = jump[end]
                        total = join(total, value)
                actual = obj.repeat(i, count, q)
                assert actual == (end, total)
                assert type(actual) is tuple and type(actual[1]) is tuple
                assert type(actual[0]) is int and all(type(v) is int for v in actual[1])


def boundaries(base):
    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        return q, None

    def join(a, b):
        assert a is b is None
        return None

    for n in (0, 1, 68):
        obj = make(base, (None,) * n, scan, join, None, width=1)
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                assert obj.query(lo, hi) == (0, None)
        for i in range(n):
            assert obj.repeat(i, 300) == (0, None)
        if n:
            for count in range(300):
                assert obj.repeat(0, count) == (0, None)
    obj = make(base, (None,) * 260, scan, join, None)
    for i in range(260):
        assert obj.repeat(i, 1025) == (0, None)


def count_work(base, use_candidate, kind):
    counts = [0, 0, 0]
    states = 31 if kind == "orbit" else 1
    data = (1,) if states > 1 else tuple(range(4096))

    def scan(piece, offset, q):
        counts[0] += 1
        counts[1] += len(piece)
        total = 0
        for x in piece:
            total += x + q
            q = (q + 1) % states
        return q, total

    def join(a, b):
        counts[2] += 1
        return a + b

    args = data, scan, join, 0
    obj = (make(base, *args, width=32, states=states) if use_candidate else
           base(*args, width=32, states=states))
    if kind == "orbit":
        replies = [obj.repeat(0, (1 << 61) - 1 - 7 * q, q) for q in range(states)]
    elif kind in ("patch", "drifting"):
        replies = [obj.query(0, len(data))]
        for i in range(24):
            pos = 1792 + (i if kind == "patch" else 32 * i)
            obj.replace(((pos, -i - 1),))
            replies.append(obj.query(0, len(data)))
    else:
        sign = 1 if kind == "growing" else -1
        replies = [obj.query(1800 - sign * i, 2296 + sign * i) for i in range(96)]
    return replies, counts


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states in (1, 7):
            traces(base, states, seed)
    large(base)
    boundaries(base)
    print("calls to scan, positions supplied, calls to join")
    for kind in ("orbit", "patch", "growing", "shrinking", "drifting"):
        ref, orig = count_work(base, False, kind)
        results, new = count_work(base, True, kind)
        assert results == ref
        print(kind, len(ref), "requests", orig, new)
    print("All differential checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])

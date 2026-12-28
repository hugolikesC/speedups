"""Run with python3 -B check.py PATH/TO/interval.py."""

import importlib.util
from random import Random
import sys

from candidate import make


class Box(tuple):
    """Immutable payload visible only through the test callbacks' accessor."""
    __slots__ = ()
    __hash__ = None

    def __new__(cls, value):
        return tuple.__new__(cls, (value,))

    @property
    def value(self):
        return tuple.__getitem__(self, 0)

    def _fail(self, *args):
        raise AssertionError("opaque value inspected")

    __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = _fail
    __bool__ = __len__ = __getitem__ = __iter__ = __repr__ = _fail


def verify(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and pair[0] == expected[0]
    assert type(pair[1]) is Box and pair[1].value == expected[1]


def interleave(base, seed, states, n, width):
    rng = Random(seed)
    values = [rng.randrange(11) for _ in range(n)]
    items = tuple(map(Box, values))
    identity = Box(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        log = []
        for i, item in enumerate(piece, offset):
            x = item.value
            log.append((q, i, x))
            q = ((x + 1) * q + i + 3) % states
        return q, Box(tuple(log))

    def join(a, b):
        return Box(a.value + b.value)

    options = dict(width=width, states=states)
    args = (items, scan, join, identity)
    test = make(base, *args, **options)
    control = base(*args, **options)
    untouched = make(base, *args, **options)
    original = scan(items, 0, 0) if items else (0, identity)
    saved = []

    def expect(indices, q):
        log = []
        for i in indices:
            x = values[i]
            log.append((q, i, x))
            q = (q * x + q + 3 + i) % states
        return q, tuple(log)

    def ask(lo, hi, q):
        want = expect(range(lo, hi), q)
        reply = test.query(lo, hi, q)
        verify(reply, want)
        verify(control.query(lo, hi, q), want)
        if lo == hi:
            assert reply[1] is identity
        saved.append((reply, want))

    ask(0, n, 0)
    for turn in range(120):
        q = rng.randrange(states)
        if turn in (44, 101):
            assert test.clear() is None and control.clear() is None
        if n and turn >= 28 and turn % 3 == 0:
            p = rng.randrange(n)
            edits = [(p, Box(12))]
            for _ in range(rng.randrange(9)):
                edits.append((rng.randrange(n), Box(rng.randrange(11))))
            edits.append((p, Box(-turn)))
            for i, item in edits:
                values[i] = item.value
            assert test.replace(tuple(edits)) is None
            assert control.replace(tuple(edits)) is None
            if turn % 2:
                ask(0, n, q)
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        ask(lo, hi, q)
        if n:
            p, count = rng.randrange(min(n, 5)), rng.randrange(24)
            want = expect([p] * count, q)
            reply = test.repeat(p, count, q)
            verify(reply, want)
            verify(control.repeat(p, count, q), want)
            saved.append((reply, want))
        if turn % 11 == 0:
            verify(untouched.query(0, n), (original[0], original[1].value))
    assert test.replace(()) is None
    ask(0, n, 0)
    del test, control, untouched
    for answer, want in saved:
        verify(answer, want)


def large_repeat(base):
    # Noncommuting ordered summaries. States 0 and 1 feed the cycle 2,3,4.
    def scan(piece, start, q):
        tokens = []
        for i, x in enumerate(piece, start):
            tokens.append((i, x, q))
            q = 2 if q == 4 else q + 1
        return q, (len(tokens), tuple(tokens[:3]), tuple(tokens[-3:]))

    def join(a, b):
        return a[0] + b[0], (a[1] + b[1])[:3], (a[2] + b[2])[-3:]

    engine = make(base, (1, 4), scan, join, (0, (), ()), states=5)
    for item in (4, 6):
        if item != 4:
            engine.replace(((1, -1), (1, item)))
        for q in range(5):
            def at(k):
                x = q + k
                return x if x < 2 else 2 + (x - 2) % 3

            for n in (0, 1, 2, 3, 4, 5, (1 << 63) - 1, 19, 2**50, 19, 19):
                front = tuple((1, item, at(i)) for i in range(min(3, n)))
                back = tuple((1, item, at(i)) for i in range(max(0, n - 3), n))
                assert engine.repeat(1, n, q) == (at(n), (n, front, back))


def exhaustive(base):
    # None is a valid contribution, distinct from the empty identity.
    def scan(piece, offset, q):
        return 0, None if None in piece else sum(piece)

    def join(a, b):
        return None if a is None or b is None else a + b

    items = tuple(None if i % 31 == 6 else i for i in range(83))
    engine = make(base, items, scan, join, 0, width=3)
    for lo in range(len(items) + 1):
        for hi in range(lo, len(items) + 1):
            want = scan(items[lo:hi], lo, 0)
            result = engine.query(lo, hi)
            assert result == want and type(result[1]) is type(want[1])


def rotations(base):
    # Reusing a cycle from another origin must not rotate its contributions.
    def scan(piece, index, q):
        return (q + 1) % 13, bytes([q])

    engine = make(base, (0,), scan, bytes.__add__, b"", states=13)
    for q in (11, 8, 1, 4, 6, 10, 9, 12, 2, 0, 3, 7, 5):
        sequence = bytes((q + i) % 13 for i in range(105))
        for count in (104, 1, 2, 0, 13, 12, 58, 3, 5, 41, 105):
            assert engine.repeat(0, count, q) == ((q + count) % 13, sequence[:count])

    def total(piece, offset, q):
        return 0, sum(i + v for i, v in enumerate(piece, offset))

    # Cross a generation boundary in the repetition store.
    engine = make(base, (4,) * 2800, total, int.__add__, 0)
    for i in range(2800):
        assert engine.repeat(i, 2) == (0, 2 * (i + 4))
    engine.replace(((0, 1), (2799, 5), (0, 9)))
    assert engine.repeat(0, 3) == (0, 27)
    assert engine.repeat(2799, 2) == (0, 5608)


def counts(base, use_candidate, case):
    visits = calls = joins = 0

    def scan(piece, offset, q):
        nonlocal visits, calls
        visits += len(piece)
        calls += 1
        if case == "first":
            return 0, piece[0]
        if case in ("cycle", "rotations"):
            return (q + 1) % 127, q
        return (q + len(piece)) % states, sum(piece)

    def join(a, b):
        nonlocal joins
        joins += 1
        if case == "first":
            return a if a is not None else b
        return a + b

    states = {"cycle": 127, "rotations": 127, "vary": 3}.get(case, 1)
    n = {"first": 4096, "bands": 8192, "vary": 2048}.get(case, 1)
    width = 16 if case == "first" else 64
    args = ((1,) * n, scan, join, None if case == "first" else 0)
    kw = dict(width=width, states=states)
    engine = make(base, *args, **kw) if use_candidate else base(*args, **kw)
    if case == "first":
        for k in range(34):
            if k:
                engine.replace(((n - 1, k + 1),))
            assert engine.query(0, n) == (0, 1)
    elif case == "bands":
        for left in range(1, 17):
            for right in range(1, 17):
                lo, hi = left * width, n - right * width
                assert engine.query(lo, hi) == (0, hi - lo)
    elif case in ("cycle", "rotations"):
        count = (1 << 52) - 1
        laps, tail = divmod(count, 127)
        for start in range(1 if case == "cycle" else 127):
            expected = laps * sum(range(127)) + sum((start + i) % 127 for i in range(tail))
            assert engine.repeat(0, count, start) == ((start + tail) % 127, expected)
    else:
        for lo in range(48):
            assert engine.query(lo, n) == ((n - lo) % states, n - lo)
    return visits, calls, joins


def main(path):
    spec = importlib.util.spec_from_file_location("reference_interval", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    base = mod.Interval
    for seed in (1, 2):
        for states in (1, 5):
            for n, w in ((0, 1), (1, 2), (31, 1), (93, 7), (155, 32)):
                interleave(base, seed, states, n, w)
    large_repeat(base)
    exhaustive(base)
    rotations(base)
    print("case | original (items, scans, joins) | candidate (items, scans, joins)")
    for case in ("first", "bands", "cycle", "rotations", "vary"):
        print(case, counts(base, False, case), counts(base, True, case))
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])

"""Compare with a reviewed interval.py, a literal walk and a doubling oracle."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value inspected")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def engines(base, items, scan, join, identity, width, states):
    options = dict(width=width, states=states)
    args = items, scan, join, identity
    return base(*args, **options), make(base, *args, **options)


def check_answer(answer, expected):
    assert type(answer) is tuple and len(answer) == 2
    end, value = answer
    assert type(end) is int and type(value) is Box
    assert (end, value.value) == expected


def mixed(base, n, w, states):
    rng = Random(1)
    data = [Box(rng.randrange(9)) for _ in range(n)]
    identity = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, x in enumerate(piece, offset):
            trace.append((i, x.value, state))
            state = (state * state + i + x.value) % states
        return state, Box(tuple(trace))

    def join(a, b):
        return Box(a.value + b.value)

    both = engines(base, tuple(data), scan, join, identity, w, states)
    saved = []

    def check(kind, a, b, state):
        indices = range(a, b) if kind == "query" else [a] * b
        trace = []
        s = state
        for i in indices:
            value = data[i].value
            trace.append((i, value, s))
            s = (s ** 2 + value + i) % states
        expected = s, tuple(trace)
        for engine in both:
            answer = getattr(engine, kind)(a, b, state)
            check_answer(answer, expected)
            if not trace:
                assert answer[1] is identity
            if len(saved) < 4 or len(trace) > 40:
                saved.append((answer, expected))

    check("query", 0, n, 0)
    for lo in range(n + 1):
        for hi in range(lo, n + 1):
            check("query", lo, hi, (lo + hi) % states)
    for turn in range(80):
        if turn % 19 == 0:
            for engine in both:
                assert engine.clear() is None
        if n and turn % 3 == 0:
            i = rng.randrange(n)
            edits = ((i, Box(30)), (i, Box(turn)), (i, data[i])) if turn % 2 else (
                (i, Box(77)), (rng.randrange(n), Box(46)), (i, Box(turn)))
            if turn == 12:
                edits = tuple((j, Box(j)) for j in range(n))
            for engine in both:
                assert engine.replace(edits) is None
                assert engine.replace(()) is None
            for j, value in edits:
                data[j] = value
        s = rng.randrange(states)
        check("query", 0, n, s)
        lo = rng.randrange(n + 1)
        check("query", lo, rng.randrange(lo, n + 1), s)
        if n:
            check("repeat", turn % n, rng.randrange(60), s)
            check("repeat", turn % n, turn % 2, s)
    for answer, expected in saved:
        check_answer(answer, expected)


def replacements(base):
    # These valid contributions must not be confused with cache misses.
    def join(a, b):
        return b if a is None else a

    def scan(piece, offset, state):
        return state, next((v for v in piece if v is not None), None)

    for engine in engines(base, (None,) * 41, scan, join, None, 3, 1):
        saved = []
        for value in (None, False, 0, Box(3), None):
            assert engine.replace(((7, Box(1)), (7, value))) is None
            for result in (engine.query(0, 41), engine.query(4, 24),
                           engine.repeat(7, 2**50 + 19), engine.repeat(7, 1)):
                assert result[1] is value and result[0] == 0
                saved.append((result, value))
        engine.clear()
        assert all(result[1] is value for result, value in saved)


def cycles(base):
    # A 31-state cycle with six incoming states. Compose affine maps in order.
    zero = (0, 1, 0)

    def compose(left, right):
        a, b, c = left
        d, e, f = right
        return a + d, b * e % 97, (c * e + f) % 97

    def step(s):
        return ((s + 1) % 31 if s < 31 else s - 1,
                (s - 12, s + 2, (3 * s + 1) % 97))

    # Independent doubling of all transitions, without cycle detection.
    levels = [[step(s) for s in range(37)]]
    for _ in range(62):
        row = levels[-1]
        levels.append([(row[t][0], compose(v, row[t][1])) for t, v in row])

    calls = [0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        assert offset == 0 and len(piece) == 1
        t, v = step(state)
        return t, Box(v)

    def join(a, b):
        calls[1] += 1
        return Box(compose(a.value, b.value))

    for name, engine in zip(("base", "candidate"),
                            engines(base, (Box(0),), scan, join, Box(zero), 1, 37)):
        calls[:] = [0, 0]
        for start in (0, 30, 36, 31, 18, 1):
            for n in ((1 << 63) - 1, 0, 1, 2, 9, 31, 32, 79, 1 << 51):
                at, value = start, zero
                for bit in range(n.bit_length()):
                    if n >> bit & 1:
                        at, part = levels[bit][at]
                        value = compose(value, part)
                check_answer(engine.repeat(0, n, start), (at, value))
                if start == 0 and n == (1 << 63) - 1:
                    print(name, "cold long repetition scans and joins", tuple(calls))


def intervals(base):
    # First present object wins. None is the identity. Count callback calls.
    items = tuple(Box(i) for i in range(1024))
    calls = [0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        return state, piece[0]

    def join(a, b):
        calls[1] += 1
        return b if a is None else a

    for name, engine in zip(("base", "candidate"),
                            engines(base, items, scan, join, None, 16, 1)):
        calls[:] = [0, 0]
        assert engine.query(0, len(items))[1] is items[0]
        cold = tuple(calls)
        for lo, hi in ((0, 1008), (16, 1024)):
            assert engine.query(lo, hi)[1] is items[lo]
        calls[:] = [0, 0]
        assert engine.query(48, 784)[1] is items[48]
        warm = tuple(calls)
        calls[:] = [0, 0]
        engine.replace(((336, Box(-1)),))
        assert engine.query(0, len(items))[1] is items[0]
        print(name, "cold, overlapping and after edit scans and joins",
              cold, warm, tuple(calls))


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for states in (1, 7):
        for n, width in ((0, 1), (1, 2), (15, 1), (21, 4), (32, 5), (34, 8)):
            mixed(base, n, width, states)
    replacements(base)
    cycles(base)
    intervals(base)
    print("PASS mixed edits, every split, ordered traces, large counts and retained replies")


if __name__ == "__main__":
    main(sys.argv[1])

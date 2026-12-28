"""Run python3 -B check.py PATH_TO_INTERVAL_PY on a trusted reference."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError("the engine inspected opaque data")

    __bool__ = __eq__ = __lt__ = __iter__ = __repr__ = forbidden


def cat(a, b):
    if a is None:
        return b
    if b is None:
        return a
    return Box(a.value + b.value)


def check_trace(base, n, width, states, seed):
    rng = Random(seed)
    items = tuple(Box(rng.randrange(6)) for _ in range(n))
    raw = [b.value for b in items]

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        out = []
        for i, item in enumerate(piece, offset):
            x = item.value
            if x:
                out.append((i, x, state))
            state = (state * 3 + x + i) % states
        return state, Box(tuple(out)) if out else None

    def fresh():
        return make(base, items, scan, cat, None, width=width, states=states)

    engine = fresh()
    untouched = fresh()
    saved = []

    def verify(pair, start, indices):
        expected = []
        state = start
        for i in indices:
            v = raw[i]
            if v:
                expected.append((i, v, state))
            state = (3 * state + v + i) % states
        assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
        assert pair[0] == state
        if expected:
            assert type(pair[1]) is Box and pair[1].value == tuple(expected)
        else:
            assert pair[1] is None
        saved.append((pair, state, tuple(expected)))

    def query(a, b, q=0):
        verify(engine.query(a, b, q), q, range(a, b))

    def replace(edits):
        assert engine.replace(edits) is None
        for i, item in edits:
            raw[i] = item.value

    original = untouched.query(0, n)
    query(0, n)
    if n:
        query(1, n)
    if n <= 15:
        for i in range(n + 1):
            for j in range(i, n + 1):
                query(i, j)
    else:
        for _ in range(60):
            query(*sorted((rng.randrange(n + 1), rng.randrange(n + 1))))
    if n:
        # Exercise admission, deferred repairs, duplicate positions and clearing.
        replace(((n - 1, Box(0)), (n - 1, Box(1))))
        for i in range(min(n, 8)):
            query(0, n)
            query(i, n)
            replace(((i, Box(i % 3)),))
            assert untouched.query(0, n)[1] is original[1]
        for pos in (0, n // 2, n - 1):
            for v in (0, 1, 2, 3):
                replace(((pos, Box(v)), (pos, Box(v + 1))))
                query(0, n)
        if n > 4:
            replace(((1, Box(1)), (2, Box(4)), (n - 1, Box(0))))
            query(0, n)
        replace(tuple((i, Box(0)) for i in range(n)))
        query(0, n)
        for _ in range(240):
            q = rng.randrange(states)
            op = rng.randrange(12)
            if op < 6:
                a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
                query(a, b, q)
            elif op < 9:
                i, length = rng.randrange(n), rng.randrange(75)
                verify(engine.repeat(i, length, q), q, [i] * length)
            elif op < 11:
                replace(tuple((rng.randrange(n), Box(rng.randrange(6)))
                              for _ in range(rng.randrange(6))))
            else:
                assert engine.clear() is None
        query(0, n)
    del engine, untouched
    for pair, state, expected in saved:
        assert pair[0] == state
        assert (pair[1].value if pair[1] is not None else ()) == expected


def check_cycles(base):
    # Compose small functions as ordered, noncommutative contributions.
    rng = Random(2)
    unit = tuple(range(5))

    def join(a, b):
        return tuple(b[v] for v in a)

    for count in (1, 2, 7, 23, 40):
        edges = tuple((rng.randrange(count), tuple(rng.randrange(5) for _ in unit))
                      for _ in range(count))

        def scan(piece, offset, state):
            assert piece == (1,) and offset == 1
            return edges[state]

        engine = make(base, (0, 1), scan, join, unit, states=count)
        powers = [edges]
        for _ in range(62):
            last = powers[-1]
            powers.append(tuple((last[t][0], join(value, last[t][1]))
                                for t, value in last))
        for _ in range(150):
            start = rng.randrange(count)
            n = rng.choice((0, 1, 8, 9, rng.randrange(70), rng.getrandbits(63), 2**63 - 1))
            q, value = start, unit
            for j in range(n.bit_length()):
                if n & (1 << j):
                    q, piece = powers[j][q]
                    value = join(value, piece)
            got = engine.repeat(1, n, start)
            assert got == (q, value) and type(got[0]) is int and type(got[1]) is tuple


def check_types(base):
    def scan(piece, offset, state):
        return state, tuple((type(x), x) for x in piece)

    def join(a, b):
        return a + b

    e = make(base, (True, 2, 3, 4), scan, join, (), width=1)
    assert e.query(0, 4)[1][0][0] is bool
    assert e.repeat(0, 9)[1][0][0] is bool
    assert e.replace(((0, 1), (1, None), (1, 2))) is None
    assert e.query(0, 4)[1][0][0] is int
    assert e.repeat(0, 9)[1][0][0] is int


def check_retirement(base):
    calls = []

    def scan(piece, offset, state):
        calls.append((offset, len(piece)))
        return state, sum(piece)

    def join(a, b):
        return a + b

    e = make(base, tuple(range(48)), scan, join, 0, width=6)
    for _ in range(2):
        e.query(0, 48)
        e.repeat(3, 19)
    assert calls == [(0, 48), (3, 1)]
    e.replace(((7, 3),))
    e.query(0, 48)
    before = len(calls)
    e.repeat(3, 19)
    assert len(calls) == before
    e.replace(tuple((i, -100) for i in range(0, 48, 6)))
    e.query(0, 48)
    assert calls[before:] == [(0, 48)]
    e.clear()
    assert e.repeat(3, 19) == (0, 57) and calls[-1] == (3, 1)
    assert e.query(0, 48) == (0, sum(-100 if i % 6 == 0 else 3 if i == 7 else i
                                     for i in range(48)))
    assert calls[-1] == (0, 48)


def counts(base):
    for mode in ("ring", "overlap", "cold", "edits", "fixed"):
        outputs = []
        for candidate in (False, True):
            work = [0, 0, 0]
            states = 31 if mode == "ring" else 1

            def scan(piece, offset, state):
                work[0] += 1
                work[1] += len(piece)
                if states == 1:
                    return 0, sum(piece)
                assert len(piece) == 1
                return (state + 1) % states, state + 1

            def join(a, b):
                work[2] += 1
                return a + b

            items = (1,) if states > 1 else tuple(range(4096))
            args = items, scan, join, 0
            e = (make(base, *args, width=64, states=states) if candidate else
                 base(*args, width=64, states=states))
            if mode == "ring":
                out = [e.repeat(0, 1 << 50, i) for i in range(31)]
            elif mode in ("edits", "fixed"):
                out = [e.query(0, 4096)]
                for i in range(32):
                    pos = 121 * i if mode == "edits" else 37
                    assert e.replace(((pos, -i - 1),)) is None
                    out.append(e.query(0, 4096))
            else:
                out = [e.query(0, 4096), e.query(1, 4095)]
                if mode == "overlap":
                    out.extend(e.query(64 * i, 4096 - 64 * j)
                               for i in range(1, 17) for j in range(1, 17))
            print(mode, "candidate" if candidate else "base", "scans/items/joins", *work)
            outputs.append(out)
        assert outputs[0] == outputs[1]


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    source = module_from_spec(spec)
    spec.loader.exec_module(source)
    base = source.Interval
    for seed in (1, 2):
        for n, w in ((0, 1), (1, 1), (9, 1), (13, 4), (67, 5), (128, 8), (129, 12)):
            for states in (1, 7):
                check_trace(base, n, w, states, seed)
    check_cycles(base)
    check_types(base)
    check_retirement(base)
    counts(base)
    print("PASS")


if __name__ == "__main__":
    main(argv[1])

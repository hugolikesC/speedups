"""Compare trusted-input engines with explicit chronological replay."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque object used outside callbacks")

    __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = __setattr__ = forbidden


def concat(a, b):
    return Box(a.value + b.value)


def differential(base, width, states, seed):
    rng = Random(seed)
    values = [Box(rng.randrange(11)) for _ in range(113)]
    identity = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for pos, item in enumerate(piece, offset):
            trace.append((pos, state, item.value))
            state = (3 * state + pos + item.value) % states
        return state, Box(tuple(trace))

    args = tuple(values), scan, concat, identity
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    saved = []

    def ask(lo, hi, start, count=None):
        state = start
        trace = []
        offsets = range(lo, hi) if count is None else (lo,) * count
        for i in offsets:
            trace.append((i, state, values[i].value))
            state = (3 * state + i + values[i].value) % states
        expected = state, tuple(trace)
        for e in engines:
            pair = (e.query(lo, hi, start) if count is None
                    else e.repeat(lo, count, start))
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and type(pair[1]) is Box
            assert (pair[0], pair[1].value) == expected
            if not trace:
                assert pair[1] is identity
            if len(saved) < 12:
                saved.append((pair, expected))

    def change(edits):
        for e in engines:
            assert e.replace(edits) is None
        for i, value in edits:
            values[i] = value

    ask(0, 0, 0)
    ask(0, 113, 0)
    ask(112, 113, 0, 31)
    change(())
    for turn in range(9):
        # Cross the same split at varying endpoints, then edit both sides.
        for j in range(17):
            ask(9 + j % 7, 97 + j % 11, turn % states)
        i = (62 + turn) % 113
        change(((i, Box(turn)), (i, Box(-turn)), (0, values[0])))
        ask(0, 113, 0)
        ask(0, 113, 0)
    change(tuple((i, Box(7 - i)) for i in reversed(range(113))))
    ask(0, 113, 0)
    ask(112, 113, 0, 31)
    for _ in range(260):
        kind = rng.randrange(12)
        if kind == 0:
            for e in engines:
                assert e.clear() is None
        elif kind < 3:
            change(tuple((rng.randrange(113), Box(rng.randrange(21)))
                         for _ in range(rng.randrange(7))))
        elif kind < 6:
            ask(rng.randrange(113), None, rng.randrange(states), rng.randrange(56))
        else:
            lo = rng.randrange(114)
            ask(lo, rng.randrange(lo, 114), rng.randrange(states))

    for e in engines:
        e.clear()
    for pair, expected in saved:
        assert (pair[0], pair[1].value) == expected


def powers(base):
    def scan(values, offset, state):
        total = 0
        for i, value in enumerate(values, offset):
            total += value + (state - 1) * (i + 1)
            state = (state + 1) % 3
        return state, total

    data = (4, -3, 7, 2)
    old = base(data, scan, add, 0, states=3)
    new = make(base, data, scan, add, 0, states=3)
    for edits in ((), ((1, 0), (1, -9)), ((3, 2**80),)):
        items = list(data)
        for i, value in edits:
            items[i] = value
        data = tuple(items)
        for e in (old, new):
            assert e.replace(edits) is None
        for i, value in enumerate(data):
            for s in range(3):
                for n in (0, 1, 2, 3, 7, 64, 2**42, 2**63 - 1):
                    rest = sum((s + j) % 3 - 1 for j in range(n % 3))
                    expected = (s + n) % 3, value * n + (i + 1) * rest
                    for e in (old, new):
                        got = e.repeat(i, n, s)
                        assert got == expected and all(type(v) is int for v in got)


def lengths(base):
    # External accounting only. The results never depend on counters.
    values = tuple(range(4096))
    jobs = {
        "short reuse": [(i % 64, i % 64 + 24) for i in range(512)],
        "shared cut": [(1472 + i % 32, 2624 + (7*i) % 31) for i in range(128)],
        "mixed widths": [(i * 17 % 973, 4096 - (19*i % 743)) for i in range(192)],
        "cold fragments": [(i, i + 7) for i in range(0, 4090, 8)],
        "cold disjoint": [(i, i + 128) for i in range(0, 4096, 128)],
    }
    for name, jobspec in jobs.items():
        counts = []
        for factory in (base, lambda *args: make(base, *args)):
            calls = [0, 0, 0]

            def scan(piece, offset, state):
                calls[0] += len(piece)
                calls[1] += 1
                return state, sum(piece)

            def join(x, y):
                calls[2] += 1
                return x + y

            engine = factory(values, scan, join, 0)
            for lo, hi in jobspec:
                assert engine.query(lo, hi) == (0, sum(values[lo:hi]))
            counts.append(tuple(calls))
        print(name, len(jobspec), "base and candidate (items, scans, joins)", counts)


def rotations(base):
    # Different transient branches enter the same cycle at different phases.
    next_state = (1, 2, 3, 4, 2, 4, 5, 7)

    def step(piece, offset, state):
        assert piece == (9,) and offset == 0
        return next_state[state], (state,)

    engine = make(base, (9,), step, add, (), states=8)
    for start in (0, 6, 3, 7, 1, 2, 4, 5):
        for n in (1, 9, 16, 17, 18, 19, 101):
            s, path = start, []
            for _ in range(n):
                path.append(s)
                s = next_state[s]
            assert engine.repeat(0, n, start) == (s, tuple(path))

    counts = []
    for factory in (base, lambda *a, **kw: make(base, *a, **kw)):
        calls = [0, 0]

        def advance(piece, offset, s):
            calls[0] += 1
            return (s + 1) % 31, s

        def join(a, b):
            calls[1] += 1
            return a + b

        view = factory((9,), advance, join, 0, states=31)
        n = 10**12
        q, r = divmod(n, 31)
        assert view.repeat(0, n) == (r, 465 * q + sum(range(r)))
        counts.append(tuple(calls))
    print("31-state ring, base and candidate (steps, joins)", counts)


def churn(base):
    values = list(range(1025))
    engine = make(base, tuple(values), lambda xs, i, s: (s, sum(xs)), add, 0, width=32)
    for j in range(10):
        for i in range(80):
            lo, hi = i * 7, 1025 - i * 4
            assert engine.query(lo, hi) == (0, sum(values[lo:hi]))
        assert engine.query(0, 1025) == (0, sum(values))
        pos = (511, 512, 1000, 1024, 23)[j % 5]
        values[pos] -= 101
        engine.replace(((pos, -7), (pos, values[pos])))
    assert engine.query(0, 1025) == (0, sum(values))


def bounded_cache(base):
    def scan(xs, offset, s):
        return s, sum(xs) + offset * len(xs) + len(xs) * (len(xs) - 1) // 2

    data = tuple(range(200))
    engine = make(base, data, scan, add, 0)
    count = 2**63 - 1
    saved = engine.repeat(5, count)
    for i in range(200):
        assert engine.repeat(i, count) == (0, 2 * i * count)
    for i in range(700):
        assert engine.repeat(i % 200, i) == (0, 2 * (i % 200) * i)
    engine.replace(((5, 2), (5, -2)))
    assert engine.repeat(5, count) == (0, 3 * count)
    engine.clear()
    assert engine.repeat(5, count) == (0, 3 * count)
    assert saved == (0, 10 * count)


def main(source):
    spec = spec_from_file_location("reference_interval", source)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for width in (1, 7, 16, 32, 128):
            for states in (1, 5):
                differential(base, width, states, seed)
    def silent(piece, offset, state):
        return state, None

    empty = make(base, (), silent, lambda a, b: None, None)
    assert empty.query(0, 0) == (0, None)
    nulls = make(base, (None,) * 200, silent, lambda a, b: None, None, width=8)
    for j in range(12):
        assert nulls.query(j, 185) == (0, None)
    assert nulls.repeat(0, 10**12) == (0, None)
    powers(base)
    rotations(base)
    churn(base)
    bounded_cache(base)
    lengths(base)
    print("OK")


if __name__ == "__main__":
    main(argv[1])

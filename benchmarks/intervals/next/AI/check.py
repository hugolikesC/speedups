"""Compare trusted-input behavior with independent folds and a supplied Interval."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, key, value):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("opaque equality")

    def __bool__(self):
        raise AssertionError("opaque truth test")


def changes(base, seed, n, width, states):
    draw = Random(seed).random

    def pick(k):
        return int(k * draw())

    def reference(rows, indices, state):
        trace = []
        for i in indices:
            v = rows[i].value
            trace.append((i, v, state))
            state = (3 * state + v + i) % states
        return state, tuple(trace)

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, item in enumerate(piece, offset):
            trace.append((i, item.value, state))
            state = (3 * state + item.value + i) % states
        return state, Box(tuple(trace))

    def join(a, b):
        return Box(a.value + b.value)

    initial = tuple(Box(pick(7)) for _ in range(n))
    unit = Box(())
    engines = (base(initial, scan, join, unit, width=width, states=states),
               make(base, initial, scan, join, unit, width=width, states=states))
    rows = list(initial)
    saved = []

    def check(actual, expected):
        assert type(actual) is tuple and len(actual) == 2
        assert type(actual[0]) is int and type(actual[1]) is Box
        assert (actual[0], actual[1].value) == expected
        saved.append((actual, expected))

    for step in range(80):
        if n and step % 3 == 0:
            p = pick(n)
            batch = ((p, Box(13)), (pick(n), Box(pick(7))), (p, Box(pick(7))))
            for i, value in batch:
                rows[i] = value
            for engine in engines:
                assert engine.replace(batch) is None
                assert engine.replace(((p, rows[p]),)) is None
        if step % 29 == 28:
            for engine in engines:
                assert engine.clear() is None
                assert engine.replace(()) is None
        if n:
            i, count, q = pick(n), pick(40), pick(states)
            expected = reference(rows, [i] * count, q)
            for engine in engines:
                check(engine.repeat(i, count, q), expected)
        lo, hi = sorted((pick(n + 1), pick(n + 1)))
        for a, b in ((lo, hi), (0, n), (lo, hi), (hi, hi)):
            q = pick(states)
            expected = reference(rows, range(a, b), q)
            for engine in engines:
                check(engine.query(a, b, q), expected)
    del engine, engines
    for actual, expected in saved:
        assert (actual[0], actual[1].value) == expected


def isolation(base):
    def scan(piece, offset, q):
        return (q + sum(piece) + len(piece)*offset + len(piece)*(len(piece)-1)//2) % 5, None

    args = ((1,) * 51, scan, lambda x, y: None, None)
    a, b = [make(base, *args, width=4, states=5) for _ in range(2)]
    old = b.query(4, 20, 3)
    assert a.query(4, 20, 3) == old == ((3 + sum(range(5, 21))) % 5, None)
    assert a.repeat(4, 5, 3) == (3, None)
    for i in range(45):
        a.replace(((43, i),))
        assert a.query(4, 20, 3) == old
    a.replace(((4, 2), (4, 3)))
    assert a.query(4, 20, 3) == ((old[0] + 2) % 5, None)
    assert a.repeat(4, 6, 3) == (0, None)
    a.clear()
    assert a.repeat(4, 6, 3) == (0, None)
    assert b.query(4, 20, 3) == old


def fragments(base):
    def scan(piece, offset, state):
        return 0, Box(tuple((offset + j, v.value) for j, v in enumerate(piece)))

    def join(a, b):
        return Box(a.value + b.value)

    for width in (65, 129, 1137):
        n = 2 * width + 43
        rows = [Box(i) for i in range(n)]
        view = make(base, tuple(rows), scan, join, Box(()), width=width)
        first = view.query(0, n)
        for t in range(21):
            change = [t, width - 2, width + 9, n - 1, t]
            if t == 10:
                change.extend(range(0, n, 10))
            for j, i in enumerate(change):
                rows[i] = Box(-t * n - j)
                view.replace(((i, rows[i]),))
            if t % 7 == 6:
                q, v = view.query(1, n - 2)
                assert q == 0 and v.value == tuple((i, rows[i].value) for i in range(1, n - 2))
            q, v = view.query(0, n)
            assert q == 0 and v.value == tuple((i, rows[i].value) for i in range(n))
        assert first[1].value == tuple((i, i) for i in range(n))


def edits(factory, rounds, doubles=False):
    draw = Random(1).random
    calls = [0, 0, 0]

    def scan(piece, offset, q):
        calls[0] += 1
        calls[1] += len(piece)
        return q, sum(piece)

    def join(a, b):
        calls[2] += 1
        return a + b

    data = [0] * 2053
    view = factory(tuple(data), scan, join, 0, width=128)
    assert view.query(0, len(data)) == (0, 0)
    for t in range(rounds):
        # One random block in each quarter. Each edit is its own call.
        for quarter in range(4):
            pos = quarter * 512 + int(512 * draw())
            data[pos] = t + 1
            view.replace(((pos, data[pos]),))
            if doubles:
                other = pos ^ 64
                data[other] = t + 1
                view.replace(((other, data[other]),))
        assert view.query(0, len(data)) == (0, sum(data))
    return tuple(calls)


def long_walk(factory):
    calls = [0, 0]

    def scan(piece, offset, state):
        calls[0] += 1
        assert piece == (7,) and offset == 2
        return (state + 1 if state < 9 else 3), 7 + offset + state

    def join(a, b):
        calls[1] += 1
        return a + b

    view = factory((5, 6, 7), scan, join, 0, states=10)
    count = (1 << 63) - 1
    q, r = divmod(count - 3, 7)
    expected = (3 + r, 30 + 105*q + sum(range(12, 12 + r)))
    assert view.repeat(2, count) == expected
    return tuple(calls)


def main(path):
    spec = spec_from_file_location("reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, w in ((0, 1), (1, 7), (13, 1), (32, 16), (73, 6), (197, 48)):
            for states in (1, 5):
                changes(base, seed, n, w, states)
    isolation(base)
    fragments(base)
    for name, factory in (("reference", base), ("candidate", lambda *a, **k: make(base, *a, **k))):
        print(name, "cold (scans, items, joins)", edits(factory, 0))
        print(name, "scattered (scans, items, joins)", edits(factory, 64))
        print(name, "paired (scans, items, joins)", edits(factory, 64, True))
        print(name, "long walk (scans, joins)", long_walk(factory))


if __name__ == "__main__":
    main(argv[1])

"""Differential checks on valid calls. Pass interval.py as the argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box(tuple):
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("opaque equality")

    __ne__ = __lt__ = __gt__ = __le__ = __ge__ = __eq__

    def __bool__(self):
        raise AssertionError("opaque truth test")


def exercise(base, states, width, seed):
    rng = Random(seed)
    data = [Box((i % 11,)) for i in range(101)]
    identity = Box(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        parts = []
        for pos, item in enumerate(piece, offset):
            parts.append((pos, item[0], state))
            state = (state * 2 + pos + item[0]) % states
        return state, Box(parts)

    def join(a, b):
        return Box(tuple(a) + tuple(b))

    params = dict(width=width, states=states)
    old = base(tuple(data), scan, join, identity, **params)
    new = make(base, tuple(data), scan, join, identity, **params)
    engines = (old, new)
    saved = []

    def check(lo, length, state, repeat=False):
        expected = []
        q = state
        for j in range(length):
            pos = lo if repeat else lo + j
            expected.append((pos, data[pos][0], q))
            q = (2 * q + data[pos][0] + pos) % states
        for engine in engines:
            result = (engine.repeat(lo, length, state) if repeat
                      else engine.query(lo, lo + length, state))
            assert type(result) is tuple and len(result) == 2
            assert type(result[0]) is int and result[0] == q
            assert type(result[1]) is Box and tuple(result[1]) == tuple(expected)
            if not length:
                assert result[1] is identity
            if engine is new and len(saved) < 32:
                saved.append((result, q, tuple(expected)))

    def edit(changes):
        for engine in engines:
            assert engine.replace(changes) is None
        for i, item in changes:
            data[i] = item

    check(0, 101, 0)
    check(3, 95, 0)
    check(4, 17, 0)
    check(99, 10, 0, True)
    edit(((99, Box((9,))), (99, Box((2,))), (4, data[4])))
    check(99, 10, 0, True)
    check(0, 101, 0)
    edit(((0, Box((3,))),))
    edit(((100, Box((8,))),))
    check(0, 101, 0)
    check(4, 17, 0)
    check(101, 0, states - 1)
    for turn in range(220):
        kind = rng.randrange(10)
        if kind < 5:
            a = rng.randrange(102)
            check(a, rng.randrange(102 - a), rng.randrange(states))
        elif kind < 7:
            check(rng.randrange(101), rng.randrange(40), rng.randrange(states), True)
        elif kind < 9:
            edit(tuple((rng.randrange(101), Box((rng.randrange(25),)))
                       for _ in range(rng.randrange(11))))
        else:
            check(0, 101, turn % states)
        if turn in (74, 160):
            for engine in engines:
                assert engine.clear() is None
    del old, new, engines, engine
    for result, q, entries in saved:
        assert result[0] == q and tuple(result[1]) == entries


def huge(base):
    def scan(piece, start, state):
        total = 0
        for index, value in enumerate(piece, start):
            total += (state + 1) * value + index
            state = (state + 1) % 5
        return state, total

    def engine():
        return make(base, (9, 2), scan, int.__add__, 0, states=5)

    first, other = engine(), engine()
    for count in (0, 1, 7, 1 << 42, (1 << 63) - 1):
        cycles, rest = divmod(count, 5)
        for state in range(5):
            factor = cycles * 15 + sum(1 + (state + i) % 5 for i in range(rest))
            assert first.repeat(1, count, state) == ((state + rest) % 5, 2 * factor + count)
            assert other.repeat(1, count, state) == ((state + rest) % 5, 2 * factor + count)
        first.replace(((1, 0), (1, -3)))
        assert first.repeat(1, count, state) == ((state + rest) % 5, count - 3 * factor)
        first.replace(((1, 2),))
        other.clear()


def counts(base, original):
    work = [0, 0]

    def scan(piece, offset, state):
        work[0] += len(piece)
        return state, min(piece)

    def join(a, b):
        work[1] += 1
        return a if a <= b else b

    def fresh():
        args = (tuple(range(1024)), scan, join, 10**9)
        return base(*args, width=16) if original else make(base, *args, width=16)

    def show(name):
        print("original" if original else "candidate", name, "scanned", work[0], "joins", work[1])

    engine = fresh()
    assert engine.query(0, 1024) == (0, 0)
    engine.replace(((1, 2000),))
    assert engine.query(0, 1024) == (0, 0)
    for name, edits in (("sparse", tuple((128*i + 3, 3000) for i in range(8))),
                        ("dense", tuple((32*i + 5, 4000) for i in range(24)))):
        work[:] = [0, 0]
        engine.replace(edits)
        assert engine.query(0, 1024) == (0, 0)
        show(name)

    engine = fresh()
    for i in range(32):
        assert engine.query(32*i, 32*i + 12) == (0, 32*i)
    work[:] = [0, 0]
    engine.replace(tuple((32*i + 15, 5000) for i in range(16)))
    for i in range(32):
        assert engine.query(32*i, 32*i + 12) == (0, 32*i)
    show("disjoint")

    # Refusing the tree on a broad write wave can leave it cold on the
    # following sparse update. Include that cost.
    engine = fresh()
    assert engine.query(0, 1024) == (0, 0)
    work[:] = [0, 0]
    engine.replace(tuple((32*i + 5, 6000) for i in range(24)))
    assert engine.query(0, 1024) == (0, 0)
    show("cold-broad")
    work[:] = [0, 0]
    engine.replace(((7, 10000),))
    assert engine.query(0, 1024) == (0, 0)
    show("then-sparse")


def main(path):
    spec = spec_from_file_location("interval_under_test", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for states in (1, 5):
        for width in (1, 7, 25, 200):
            for seed in (1, 2):
                exercise(base, states, width, seed)
    huge(base)
    for n in (0, 65):
        obj = make(base, (None,) * n, lambda p, i, s: (s, None),
                   lambda a, b: None, None, width=4)
        assert obj.query(0, n) == (0, None)
        assert obj.replace(()) is None
        if n:
            assert obj.query(1, n) == (0, None)
            assert obj.repeat(0, 5000) == (0, None)
    counts(base, True)
    counts(base, False)
    print("ok")


if __name__ == "__main__":
    main(argv[1])

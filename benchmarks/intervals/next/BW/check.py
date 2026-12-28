"""Run python3 -B check.py PATH_TO_INTERVAL after reviewing the supplied module."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ('_value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, '_value', value)

    def forbidden(self, *args):
        raise AssertionError('opaque object accessed')

    __setattr__ = __eq__ = __lt__ = __getitem__ = __bool__ = __iter__ = forbidden
    __repr__ = __str__ = __len__ = forbidden


def callbacks(states):
    empty = Opaque((0, 0, (), ()))

    def join(a, b):
        m, x, head, first = a._value
        n, y, second, tail = b._value
        return Opaque((m + n, x + y, (head + second)[:5], (first + tail)[-5:]))

    def scan(items, offset, state):
        assert type(items) is tuple and items
        tokens = []
        total = 0
        for i, item in enumerate(items, offset):
            v = item._value
            tokens.append((i, state, v))
            total += (state - v) * (i + 1)
            state = (state * state + i + 2 * v + 1) % states
        return state, Opaque((len(items), total, tuple(tokens[:5]), tuple(tokens[-5:])))

    return scan, join, empty


def exact(answer, expected):
    assert type(answer) is tuple and len(answer) == 2
    assert type(answer[0]) is int and type(answer[1]) is Opaque
    assert answer[0] == expected[0] and answer[1]._value == expected[1]._value


def differential(base, seed):
    rng = Random(seed)
    pick = rng.randrange
    retained = []
    for n, width, states in ((0, 4, 1), (1, 1, 3), (19, 1, 5),
                              (69, 4, 1), (131, 7, 9), (65, 128, 7)):
        data = tuple(Opaque(pick(21) - 10) for _ in range(n))
        scan, join, identity = callbacks(states)
        args = data, scan, join, identity
        opts = dict(width=width, states=states)
        engines = [(make(base, *args, **opts), base(*args, **opts), list(data))
                   for _ in range(2)]
        for step in range(180):
            engine, ref, items = engines[step % 2]
            state = pick(states)
            if step in (60, 61, 121):
                assert engine.clear() is ref.clear() is None
            if n and step % 6 < 3:
                edits = tuple((pick(n), Opaque(pick(19) - 9)) for _ in range(pick(7)))
                i = pick(n)
                edits += ((i, items[i]), (i, Opaque(2)), (i, Opaque(-3)))
                assert engine.replace(edits) is ref.replace(edits) is None
                for p, value in edits:
                    items[p] = value
            lo = pick(n + 1)
            for a, b in ((lo, pick(lo, n + 1)), (0, n), (n, n)):
                got = engine.query(a, b, state)
                expected = scan(tuple(items[a:b]), a, state) if b > a else (state, identity)
                if a == b:
                    assert got[1] is identity
                exact(got, expected)
                exact(ref.query(a, b, state), expected)
                retained.append((got, expected))
            if n:
                i = pick(n)
                count = rng.choice((0, 1, 2, 3, 9, 33, 120, 1 << 39, 2**63 - 1))
                got = engine.repeat(i, count, state)
                expected = ref.repeat(i, count, state)
                exact(got, expected)
                if count < 200:
                    q, total = state, identity
                    for _ in range(count):
                        q, value = scan((items[i],), i, q)
                        total = join(total, value)
                    exact(got, (q, total))
                retained.append((got, expected))
        del engines, engine, ref
    for answer, expected in retained:
        exact(answer, expected)


def boundaries(base):
    data = tuple(Opaque(i) for i in range(67))
    scan, join, identity = callbacks(5)
    engine = make(base, data, scan, join, identity, width=3, states=5)
    items = list(data)
    assert engine.replace(()) is None
    for i in (42, 42, 42, 42, 1, 1, 1, 0, 66, 66):
        items[i] = Opaque(2 - items[i]._value)
        engine.replace(((i, items[i]),))
        if i == 42 and items[i]._value != 42:
            continue
        # The very first query follows two writes at the same position.
        for lo, hi in ((0, 33), (0, 67), (1, 60), (14, 67), (42, 43)):
            for q in range(5):
                exact(engine.query(lo, hi, q), scan(tuple(items[lo:hi]), lo, q))
    for i in range(len(items)):
        exact(engine.repeat(i, 1), scan((items[i],), i, 0))

    for change in range(12):
        edits = tuple((p, Opaque(change + p)) for p in (52, 4, 52, 31, 5))
        engine.replace(edits)
        for p, item in edits:
            items[p] = item
        for lo, hi in ((0, 67), (1, 63), (4, 53), (6, 28), (30, 54)):
            q = change % 5
            exact(engine.query(lo, hi, q), scan(tuple(items[lo:hi]), lo, q))
        exact(engine.repeat(52, 1), scan((items[52],), 52, 0))

    # All cuts, non-power-of-two final leaf, and exact-cache eviction.
    for i in range(68):
        for j in range(i, 68):
            expected = scan(tuple(items[i:j]), i, 0) if i < j else (0, identity)
            exact(engine.query(i, j), expected)


def eviction(base):
    # Independent orbits with a tail, shared step states and a nonnumeric
    # contribution. Crossing the path budget must leave old answers intact.
    def scan(piece, offset, state):
        for _ in piece:
            state = state + 1 if state < 31 else 7
        return state, None

    eng = make(base, (None,) * 320, scan, lambda a, b: None, None, states=32)
    saved = []
    for idx in range(320):
        count = 2**63 - idx - 1
        result = eng.repeat(idx, count)
        expected = (7 + (count - 7) % 25, None)
        assert result == expected
        saved.append((result, expected))
    eng.clear()
    assert all(actual == expected for actual, expected in saved)


def counts(base, candidate):
    meter = [0, 0, 0]

    def scan(piece, offset, state):
        meter[0] += 1
        meter[1] += len(piece)
        return (state + len(piece)) % 17, sum(piece)

    def join(a, b):
        meter[2] += 1
        return a + b

    def build(data):
        args = data, scan, join, 0
        if candidate:
            return make(base, *args, width=64, states=17)
        return base(*args, width=64, states=17)

    def take():
        result = tuple(meter)
        meter[:] = [0, 0, 0]
        return result

    n = 4099
    engine = build((0,) * n)
    assert engine.query(0, n) == (n % 17, 0)
    startup = take()
    for x in range(1, 11):
        engine.replace(((2057, x),))
        assert engine.query(0, n) == (n % 17, x)
        if x == 2:
            learning = take()
    steady = take()
    engine = build((0,) * n)
    assert engine.query(0, n) == (n % 17, 0)
    for x in range(1, 11):
        engine.replace(((97, x), (3830, x), (1011, x)))
        assert engine.query(0, n) == (n % 17, 3 * x)
    scattered = take()
    engine = build((1,))
    turns = (1 << 40) - 1
    for r in range(17):
        count = turns * 17 + r
        assert engine.repeat(0, count) == (r, count)
        if r == 0:
            cycle = take()
    tails = take()

    # Adverse input: each disjoint short request is used only once.
    engine = build(tuple(range(n)))
    for p in range(0, 4096, 8):
        assert engine.query(p, p + 8) == (8, 8 * p + 28)
    cold = take()
    for p in range(0, 4096, 8):
        assert engine.query(p, p + 8) == (8, 8 * p + 28)
    replay = take()
    return startup, learning, steady, scattered, cycle, tails, cold, replay


def main(path):
    spec = spec_from_file_location('interval_reference', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    boundaries(base)
    eviction(base)
    differential(base, 1)
    differential(base, 2)
    print('scans, positions, joins for startup, learning, steady, scattered, cycle, tails, cold, replay')
    print('reference', counts(base, False))
    print('candidate', counts(base, True))


if __name__ == '__main__':
    main(sys.argv[1])

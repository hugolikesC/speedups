"""Run with the reviewed interval.py path as the only argument."""

import importlib.util
from random import Random
import sys

from candidate import make


class Box(tuple):
    """Only the test oracle and callbacks may read the contents."""
    __slots__ = ()
    __hash__ = None

    def fail(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __ne__ = __bool__ = __lt__ = __gt__ = __le__ = __ge__ = fail
    __repr__ = __str__ = fail

    def __call__(self, *args):
        return self[0](*args)


def engines(base, items, scan, join, unit, width, states=1):
    scan, join = Box((scan,)), Box((join,))
    return (make(base, items, scan, join, unit, width=width, states=states),
            base(items, scan, join, unit, width=width, states=states))


def ordered(base, seed, states, width):
    rng = Random(seed)
    n = 73
    data = [Box((rng.randrange(8),)) for _ in range(n)]
    unit = Box(((),))

    def scan(piece, offset, state):
        assert type(piece) is tuple and len(piece)
        sequence = []
        for i, atom in enumerate(piece, offset):
            sequence.append((state, i, atom[0]))
            state = (state * 2 + i + atom[0]) % states
        return state, Box((tuple(sequence),))

    def join(a, b):
        return Box((a[0] + b[0],))

    pair = engines(base, tuple(data), scan, join, unit, width, states)
    saved = []
    for t in range(300):
        if t in (100, 240):
            for engine in pair:
                assert engine.clear() is None
        if t and t % 7 == 0:
            k = rng.randrange(n)
            changes = [(k, Box((5,))), (k, data[k] if t % 3 else Box((2,)))]
            changes.extend((rng.randrange(n), Box((rng.randrange(10),)))
                           for _ in range(rng.randrange(8)))
            for engine in pair:
                assert engine.replace(tuple(changes)) is None
            for i, v in changes:
                data[i] = v
        initial = rng.randrange(states)
        if t % 3 == 2:
            k, size = rng.randrange(n), rng.randrange(90)
            positions = (k,) * size
            def operation(e):
                return e.repeat(k, size, initial)
        else:
            l, r = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            if t % 5 == 0:
                l, r = 0, n
            positions = range(l, r)
            def operation(e):
                return e.query(l, r, initial)
        state, expect = initial, []
        for i in positions:
            x = data[i][0]
            expect.append((state, i, x))
            state = (2 * state + i + x) % states
        for engine in pair:
            ans = operation(engine)
            assert type(ans) is tuple and type(ans[0]) is int and type(ans[1]) is Box
            assert ans[0] == state and ans[1][0] == tuple(expect)
            if t % 17 == 0:
                saved.append((ans, state, tuple(expect)))
    del engine, pair
    for (s, result), wanted, sequence in saved:
        assert s == wanted and result[0] == sequence


def selection(base):
    # Keep all tied representatives. A tie can end an otherwise selective run.
    unit = Box((10000, ()))

    def join(a, b):
        if a[0] == b[0]:
            return Box((a[0], a[1] + b[1]))
        return a if a[0] < b[0] else b

    def scan(piece, lo, state):
        total = unit
        for x in piece:
            total = join(total, x)
        return 0, total

    data = [Box(((17 * i) % 43, (i,))) for i in range(43)]
    a, b = engines(base, tuple(data), scan, join, unit, 4)
    saved = []
    edits = ((), ((4, Box((-1, (4,)))),), ((7, Box((-2, (7,)))),
             (31, Box((-3, (31,))))), ((32, Box((-3, (32,)))),),
             ((32, Box((4, (32,)))),), ((0, Box((-7, (0,)))),))
    for batch in edits:
        for i, v in batch:
            data[i] = v
        assert a.replace(batch) is b.replace(batch) is None
        spans = [(0, 40), (1, 42), (2, 43)]
        spans.extend((i, j) for i in range(44) for j in range(i, 44))
        for l, r in spans:
            best = min((v[0] for v in data[l:r]), default=10000)
            ids = tuple(i for i in range(l, r) if data[i][0] == best)
            for e in (a, b):
                state, result = e.query(l, r)
                assert state == 0 and result[0] == best and result[1] == ids
                if l == 0 and r == 43:
                    saved.append((result, best, ids))
    for old, score, ids in saved:
        assert old[0] == score and old[1] == ids


def identities(base):
    # Squaring the nonidentity first gives the identity, then stays there.
    values = Box((0,)), Box((1,))
    for e in engines(base, (values[1],), lambda p, i, s: (s, p[0]),
                     lambda x, y: values[(x[0] + y[0]) % 2], values[0], 1):
        for count in ((1 << 63) - 1, 0, 1, 2, 3, 1 << 62, 17):
            state, v = e.repeat(0, count)
            assert state == 0 and v is values[count % 2]
    for e in engines(base, (None,) * 23, lambda p, i, s: (0, None),
                     lambda a, b: None, None, 3):
        assert e.query(0, 23) == (0, None)
        assert e.repeat(9, 1 << 60) == (0, None)
        assert e.replace(((21, Box(())),)) is None
        assert e.query(5, 23) == (0, None)
        assert e.clear() is None
    for e in engines(base, (), lambda *args: 1 / 0, lambda *args: 1 / 0, None, 1, 3):
        assert e.query(0, 0, 2) == (2, None)
        assert e.replace(()) is e.clear() is None


def orbit(base):
    # These counters are diagnostic only. They never influence callback results.
    totals = []
    for original in (True, False):
        stats = [0, 0]

        def scan(piece, i, s):
            assert len(piece) == 1
            stats[0] += 1
            return (s + 1) % 97, s + i

        def join(x, y):
            stats[1] += 1
            return x + y

        args = (tuple([None] * 4), scan, join, 0)
        e = base(*args, states=97) if original else make(base, *args, states=97)
        for start, count in ((0, 1 << 50), (37, (1 << 63) - 1), (2, 5), (33, 97)):
            laps, tail = divmod(count, 97)
            value = laps * sum(range(97)) + count * 3
            value += sum((start + j) % 97 for j in range(tail))
            assert e.repeat(3, count, start) == ((start + count) % 97, value)
            if start == 0:
                totals.append(tuple(stats))
    print("cold 97-state cycle, scans and joins, base then candidate", totals)


def ranges(base):
    # Record touched positions and joins separately. Each run starts cold.
    increasing = tuple(Box((i,)) for i in range(2048))
    spans = tuple(((13*i) % 769, 2047 - (7*i) % 768) for i in range(192))
    for original in (True, False):
        stats = [0, 0]

        def scan(piece, offset, state):
            stats[0] += len(piece)
            return state, min(piece, key=lambda x: x[0])

        def earlier(a, b):
            stats[1] += 1
            return a if a[0] <= b[0] else b

        args = increasing, scan, earlier, Box((5000,))
        e = base(*args, width=32) if original else make(base, *args, width=32)
        for l, r in spans:
            assert e.query(l, r)[1] is increasing[l]
        partial = tuple(stats)
        e.clear()
        stats[:] = [0, 0]
        assert e.query(0, 2048)[1] is increasing[0]
        cold = tuple(stats)
        stats[:] = [0, 0]
        for i in range(64):
            e.replace(((2016, Box((3000 + i,))),))
            assert e.query(0, 2048)[1] is increasing[0]
        print("base" if original else "candidate", "positions and joins",
              "partial", partial, "one full scan", cold, "64 edits", tuple(stats))


def main(path):
    spec = importlib.util.spec_from_file_location("trusted_interval", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states, width in ((1, 1), (1, 7), (1, 100), (6, 3), (11, 8)):
            ordered(base, seed, states, width)
    selection(base)
    identities(base)
    orbit(base)
    ranges(base)
    print("ok")


if __name__ == "__main__":
    main(sys.argv[1])

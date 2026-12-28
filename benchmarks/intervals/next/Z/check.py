"""Run with the path to the trusted interval.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque(tuple):
    """Allow the callbacks to read fields, forbid comparison and truth tests."""
    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque item or answer inspected")

    __eq__ = __ne__ = __lt__ = __bool__ = __repr__ = forbidden


class Scanner:
    __hash__ = None

    def __call__(self, piece, offset, state):
        assert type(piece) is tuple and len(piece)
        events = []
        for pos, item in enumerate(piece, offset):
            events.append((pos, state, item[0]))
            state = (state * 3 + item[0] + pos) % 7
        return state, Opaque(events)


class Append:
    __hash__ = None

    def __call__(self, a, b):
        return Opaque(a + b)


def exact(pair, expected):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Opaque
    assert (pair[0], tuple(pair[1])) == expected


def trace(base, seed, width):
    random = Random(seed).random

    def draw(n):
        return int(random() * n)

    n = 1543
    items = tuple(Opaque((draw(19),)) for _ in range(n))
    engines = [make(base, items, Scanner(), Append(), Opaque(), width=width, states=7)
               for _ in range(2)]
    models = [[x[0] for x in items] for _ in engines]
    saved = []

    def verify(k, answer, state, positions):
        events = []
        for pos in positions:
            val = models[k][pos]
            events.append((pos, state, val))
            state = (3 * state + val + pos) % 7
        expected = state, tuple(events)
        exact(answer, expected)
        if len(saved) < 6:
            saved.append((answer, expected))

    def edit(k, pairs):
        changes = tuple((p, Opaque((v,))) for p, v in pairs)
        assert engines[k].replace(changes) is None
        for p, v in pairs:
            models[k][p] = v

    for j in range(150):
        k = j % 2
        engine = engines[k]
        s = draw(7)
        if j < 24:
            # Reuse clipped spans, then subdivide paths under repeated writes.
            if j >= 4:
                edit(k, ((27, 3), (n - 1, j), (27, j + 1)))
            lo, hi, s = 0, n, k
        else:
            if not draw(5):
                edit(k, tuple((draw(n), draw(19)) for _ in range(draw(14))))
            if not draw(20):
                assert engine.clear() is None
            lo, hi = sorted((draw(n + 1), draw(n + 1)))
        verify(k, engine.query(lo, hi, s), s, range(lo, hi))
        pos, count = draw(n), draw(97)
        verify(k, engine.repeat(pos, count, s), s, [pos] * count)
        verify(k, engine.query(hi, hi, s), s, ())
    for k, engine in enumerate(engines):
        for s in range(7):
            for lo, hi in ((0, n), (1, n - 1), (0, 127), (0, 128), (129, 511),
                           (0, 512), (31, 544), (513, n), (n, n)):
                verify(k, engine.query(lo, hi, s), s, range(lo, hi))
        edit(k, ())
        edit(k, tuple((i, 12) for i in range(0, n, 3)))
        verify(k, engine.query(0, n), 0, range(n))
    del engine, engines
    for answer, expected in saved:
        exact(answer, expected)


def powers(base):
    # Keep first and last events as well as length. Concatenation is ordered.
    unit = (0, (), ())

    def combine(a, b):
        return a[0] + b[0], (a[1] + b[1])[:5], (a[2] + b[2])[-5:]

    def scan(piece, pos, state):
        marks = tuple((pos + j, item, (state + j) % 11) for j, item in enumerate(piece))
        return (state + len(piece)) % 11, (len(piece), marks[:5], marks[-5:])

    x = make(base, tuple(range(45)), scan, combine, unit, states=11)
    for item in (33, -7, 5):
        assert x.replace(((33, 14), (33, item))) is None
        for n in (0, 1, 2, 9, 10**12 + 1, (1 << 63) - 1, 1 << 62):
            def marks(start, end):
                return tuple((33, item, (4 + j) % 11) for j in range(start, end))
            expected = ((4 + n) % 11, (n, marks(0, min(5, n)), marks(max(n - 5, 0), n)))
            result = x.repeat(33, n, 4)
            assert result == expected and type(result) is type(result[1]) is tuple
            assert x.repeat(33, n, 4) == expected
        for i in range(45):
            x.repeat(i, 11, i % 11)
    assert x.clear() is None
    assert x.repeat(33, 1) == (1, (1, ((33, 5, 0),), ((33, 5, 0),)))


def nulls(base):
    def scan(piece, lo, state):
        return state, None

    for n in (0, 1, 128, 129, 4097):
        x = make(base, (None,) * n, scan, lambda a, b: None, None, width=1)
        for i in range(3):
            assert x.query(0, n) == (0, None)
            if n:
                assert x.replace(((n - 1, None),)) is None
                assert x.repeat(n - 1, 10**15) == (0, None)
        assert x.clear() is None


def count(factory, ranges):
    scans = items = joins = 0

    def scan(piece, lo, state):
        nonlocal scans, items
        scans += 1
        items += len(piece)
        return state, sum(piece)

    def plus(a, b):
        nonlocal joins
        joins += 1
        return a + b

    data = (1,) * 8197
    x = factory(data, scan, plus, 0, width=32)
    for lo, hi in ranges:
        assert x.query(lo, hi) == (0, hi - lo)
    return scans, items, joins


def sparse(factory):
    sizes = []

    def scan(piece, offset, state):
        sizes.append(len(piece))
        return state, sum(piece)

    x = factory((1,) * 8197, scan, int.__add__, 0, width=32)
    steps = []
    for i in range(10):
        if i:
            assert x.replace(((1000, i + 1),)) is None
        sizes.clear()
        assert x.query(0, 8197) == (0, 8197 + i)
        steps.append(sum(sizes))
    return steps


def main(path):
    spec = spec_from_file_location("interval_reference", path)
    ref = module_from_spec(spec)
    spec.loader.exec_module(ref)
    base = ref.Interval
    for seed, width in ((1, 1), (2, 47)):
        trace(base, seed, width)
    powers(base)
    nulls(base)

    def new(*args, **kwargs):
        return make(base, *args, **kwargs)

    print("scan calls, items scanned, joins")
    for name, ranges in (
        ("tiny recurring", [(i % 8, i % 8 + 41) for i in range(160)]),
        ("recurring", [(i % 8, i % 8 + 73) for i in range(160)]),
        ("cold wide", [(1, 8196), (0, 8197)]),
        ("disjoint", [(200 * i, 200 * i + 160) for i in range(40)]),
        ("sliding", [(32 * i, 32 * i + 96) for i in range(80)]),
        ("traffic change", [(i, i + 41) for i in range(65)] + [(4, 45)] * 200),
    ):
        print(name, "base", count(base, ranges), "candidate", count(new, ranges))
    print("items per full query under repeated edits", sparse(base), sparse(new))
    print("differential checks passed")


if __name__ == "__main__":
    main(sys.argv[1])

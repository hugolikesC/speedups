"""Pass the reference interval.py path as the only argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box(tuple):
    """Immutable and inaccessible except to the test's callbacks and oracle."""

    __slots__ = ()
    __hash__ = None

    def forbidden(self, *args):
        raise AssertionError("opaque object inspected")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = forbidden
    __bool__ = __str__ = __repr__ = __getitem__ = __len__ = __iter__ = forbidden

    @property
    def value(self):
        return tuple.__getitem__(self, 0)


def box(x):
    return Box((x,))


def verify(reply, expected):
    assert type(reply) is tuple and len(reply) == 2
    assert type(reply[0]) is int and type(reply[1]) is Box
    assert (reply[0], reply[1].value) == expected


def exercise(base, rng, n, width, states):
    initial = tuple(box(rng.randrange(-9, 10)) for _ in range(n))
    data = list(initial)
    empty = box(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        tokens = []
        for pos, item in enumerate(piece, offset):
            tokens.append((pos, q, item.value))
            q = (3 * q + item.value + pos + 1) % states
        return q, box(tuple(tokens))

    def join(a, b):
        return box(a.value + b.value)

    def fresh():
        return make(base, initial, scan, join, empty, width=width, states=states)

    view, untouched = fresh(), fresh()
    saved = []

    def check(result, indices, q):
        tokens = []
        for i in indices:
            x = data[i].value
            tokens.append((i, q, x))
            q = (q * 3 + i + x + 1) % states
        expected = q, tuple(tokens)
        verify(result, expected)
        if not tokens:
            assert result[1] is empty
        saved.append((result, expected))

    check(view.query(0, n), range(n), 0)
    assert view.replace(()) is None
    if not n:
        assert view.clear() is None
        return

    for t in range(88):
        q = rng.randrange(states)
        if t in (36, 76):
            assert view.clear() is None
        if t < 20 or t % 3 == 1:
            if t < 20:
                positions = [0, n // 2, n - 1, 0] if t % 4 else [n // 2]
            else:
                positions = [rng.randrange(n) for _ in range(rng.randrange(13))]
            edits = tuple((i, box(rng.randrange(-7, 8))) for i in positions)
            assert view.replace(edits) is None
            for pos, value in edits:
                data[pos] = value
        if t % 2 == 0:
            pos = rng.randrange(n)
            count = rng.randrange(30)
            check(view.repeat(pos, count, q), [pos] * count, q)
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        check(view.query(a, b, q), range(a, b), q)
        check(view.query(0, n, q), range(n), q)
        if t % 11 == 0:
            assert view.replace(((0, data[0]),)) is None
            check(view.query(0, n, q), range(n), q)
    assert view.clear() is None
    check(view.query(0, n), range(n), 0)
    data[:] = initial
    check(untouched.query(0, n), range(n), 0)
    del view, untouched
    for reply, expected in saved:
        verify(reply, expected)


def huge(base):
    # Ordered first and last tokens plus length, with None for an empty word.
    for states in (1, 5, 19):
        def scan(piece, start, q):
            first = start, q, piece[0]
            for i, item in enumerate(piece, start):
                last = i, q, item
                q = (q + i + item) % states
            return q, (len(piece), first, last)

        def join(a, b):
            if a is None:
                return b
            if b is None:
                return a
            return a[0] + b[0], a[1], b[2]

        engine = make(base, (3, 2, 4), scan, join, None, width=1, states=states)
        for value in (4, 7, -3):
            assert engine.replace(((2, 99), (2, value))) is None
            for count in (0, 1, 2**62, 10**12 + 3, 2**63 - 1):
                q = 4 % states
                end = (q + count * (2 + value)) % states
                last = (end - 2 - value) % states
                expected = (count, (2, q, value), (2, last, value)) if count else None
                assert engine.repeat(2, count, q) == (end, expected)
            assert engine.clear() is None


def work(base, states, dense):
    # Counters are observers only. No returned value depends on them.
    n, width = 2051, 64
    initial = tuple(i % 17 for i in range(n))
    count = [0, 0]

    def scan(piece, offset, q):
        count[0] += len(piece)
        total = 0
        for i, x in enumerate(piece, offset):
            total += q - x
            q = (q + i + x) % states
        return q, total

    def join(a, b):
        count[1] += 1
        return a + b

    def build(factory):
        return factory(initial, scan, join, 0, width=width, states=states)

    baseline = build(base)
    view = make(base, initial, scan, join, 0, width=width, states=states)
    costs = [[0, 0], [0, 0]]
    here = range(0, n, width) if dense else (73, 1481)
    rounds = 6 if dense else 32
    data = list(initial)
    for r in range(rounds + 1):
        edits = tuple((i, r * 37 + i) for i in here) if r else ()
        for i, x in edits:
            data[i] = x
        q = r % states
        expected = scan(tuple(data), 0, q)
        for j, engine in enumerate((baseline, view)):
            count[:] = (0, 0)
            assert engine.replace(edits) is None
            assert engine.query(0, n, q) == expected
            costs[j][0] += count[0]
            costs[j][1] += count[1]
    print("states", states, "queries", rounds + 1, "edits per batch", len(here),
          "positions and joins, reference then candidate", costs)


def main(path):
    spec = spec_from_file_location("reference_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        rng = Random(seed)
        for n, width, states in ((0, 4, 2), (1, 8, 1), (9, 1, 2), (17, 128, 3),
                                 (33, 2, 1), (61, 5, 4), (71, 7, 16), (85, 3, 23)):
            exercise(base, rng, n, width, states)
    huge(base)
    work(base, 1, False)
    work(base, 3, False)
    work(base, 1, True)
    print("All checks passed")


if __name__ == "__main__":
    main(sys.argv[1])

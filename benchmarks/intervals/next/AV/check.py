"""Run with the reference interval.py path as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, *args):
        raise AssertionError("mutated an immutable object")

    def __eq__(self, other):
        raise AssertionError("compared opaque objects")

    def __bool__(self):
        raise AssertionError("tested an opaque value")


def verify(pair, expected):
    assert type(pair) is tuple and len(pair) == 2
    assert type(pair[0]) is int and pair[0] == expected[0]
    assert type(pair[1]) is Opaque and pair[1].value == expected[1]


def exercise(base, seed, n, width, states):
    rng = Random(seed)
    items = tuple(Opaque(rng.randrange(-8, 9)) for _ in range(n))
    data = list(items)
    empty = Opaque(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        terms = []
        for i, x in enumerate(piece, offset):
            terms.append((i, q, x.value))
            q = (2 * q + x.value + i) % states
        return q, Opaque(tuple(terms))

    def join(a, b):
        return Opaque(a.value + b.value)

    subject = make(base, items, scan, join, empty, width=width, states=states)
    control = base(items, scan, join, empty, width=width, states=states)
    other = make(base, items, scan, join, empty, width=width, states=states)
    saved = []
    for t in range(120):
        q = rng.randrange(states)
        if t % 37 == 0:
            assert subject.clear() is control.clear() is None
        if n and t % 9 == 4:
            i = rng.randrange(n)
            edits = ((i, Opaque(11)), (rng.randrange(n), Opaque(-1)),
                     (i, Opaque(t)), (i, data[i] if t % 2 else Opaque(7)))
            for pos, val in edits:
                data[pos] = val
        else:
            edits = ()
        assert subject.replace(edits) is control.replace(edits) is None

        if n and t % 4 == 1:
            i, k = rng.randrange(n), rng.randrange(67)
            indices = (i,) * k
            actual = subject.repeat(i, k, q)
            reference = control.repeat(i, k, q)
        else:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
            if t % 5 == 0:
                lo, hi = 0, n
            indices = range(lo, hi)
            actual = subject.query(lo, hi, q)
            reference = control.query(lo, hi, q)
        terms = []
        for i in indices:
            value = data[i].value
            terms.append((i, q, value))
            q = (q + q + i + value) % states
        expected = q, tuple(terms)
        verify(actual, expected)
        verify(reference, expected)
        if not indices:
            assert actual[1] is empty
        if t % 8 == 0:
            saved.append((actual, expected))
    if n:
        assert other.query(0, n)[1].value == scan(items, 0, 0)[1].value
    del subject
    for pair, expected in saved:
        verify(pair, expected)


def large(base):
    def scan(piece, offset, state):
        total = 0
        for i, step in enumerate(piece, offset):
            total += step + i + state
            state = (state + 1) % 5
        return state, total

    engine = make(base, (0, -3, 7), scan, int.__add__, 0, states=5)
    for value in (7, 10, -4):
        engine.replace(((2, value),))
        for q in range(5):
            for count in (0, 1, 7, 127, 2**48 + 19, 2**63 - 1):
                cycles, rem = divmod(count, 5)
                points = 10 * cycles + sum((q + j) % 5 for j in range(rem))
                expected = (q + count) % 5, (value + 2) * count + points
                assert engine.repeat(2, count, q) == expected
                assert engine.repeat(2, count, q) == expected


def boundary_edits(base):
    def scan(piece, offset, state):
        return state, tuple((i, value) for i, value in enumerate(piece, offset))

    values = tuple(range(600))
    data = list(values)
    engine = make(base, values, scan, tuple.__add__, (), width=128)
    for i in range(120):
        a, b = i, i + 128
        assert engine.query(a, b) == (0, tuple(enumerate(data[a:b], a)))
    engine.replace(((0, -7),))
    data[0] = -7
    assert engine.query(120, 248) == (0, tuple(enumerate(data[120:248], 120)))
    for edits in ((), ((116, -1), (196, -2), (116, -3)), ((225, -4),)):
        engine.replace(edits)
        for i, value in edits:
            data[i] = value
        # Changing both boundaries exercises the moving center. Changes to
        # each side alone also test noncommutative order and absolute offsets.
        for i in range(140):
            for a, b in ((i, i + 128), (i, i + 133), (i - 1 if i else i, i + 128)):
                assert engine.query(a, b) == (0, tuple(enumerate(data[a:b], a)))
    assert engine.clear() is None
    for i in range(1200):
        a, b = i % 61, 150 + (i // 61)
        assert engine.query(a, b) == (0, tuple(enumerate(data[a:b], a)))

    # After a left edit the right half needs a different incoming state.
    def tagged(piece, offset, state):
        result = []
        for i, x in enumerate(piece, offset):
            result.append((state, i))
            state = (state + x) % 3
        return state, tuple(result)

    stateful = make(base, values, tagged, tuple.__add__, (), states=3)
    data = list(values)
    for i in range(75):
        pos = 30 if i % 2 else 170
        data[pos] += 1
        stateful.replace(((pos, data[pos] - 2), (pos, data[pos])))
        for q in range(3):
            assert stateful.query(20, 180, q) == tagged(data[20:180], 20, q)


def pressure(base):
    # Many state entries, a clipped final block and both sparse and dense edits.
    def scan(piece, offset, state):
        return state, sum(piece) + len(piece) * state

    values = list(range(517))
    engine = make(base, tuple(values), scan, int.__add__, 0, width=1, states=8)
    for edits in ((), ((516, -1),), tuple((i, -i) for i in range(517))):
        assert engine.replace(edits) is None
        for i, x in edits:
            values[i] = x
        for q in range(8):
            assert engine.query(0, 517, q) == (q, sum(values) + 517 * q)
            assert engine.query(3, 516, q) == (q, sum(values[3:516]) + 513 * q)
            for i in range(0, 517, 11):
                count = 2**35 + i
                assert engine.repeat(i, count, q) == (q, (values[i] + q) * count)


def compare_work(base):
    class Meter:
        def __init__(self):
            self.calls = self.visits = self.joins = 0

        def scan(self, piece, offset, state):
            self.calls += 1
            self.visits += len(piece)
            return state, sum(piece)

        def join(self, a, b):
            self.joins += 1
            return a + b

    items = tuple(range(4096))
    for name, requests in (
        ("grid", [(a, b) for a in range(32, 56) for b in range(160, 184)]),
        ("slide", [(i, i + 128) for i in range(256)]),
        ("disjoint", [(i, i + 64) for i in range(0, 4096, 64)]),
        ("edit", [(32, 224)] * 65),
    ):
        for label in ("original", "candidate"):
            m = Meter()
            args = items, m.scan, m.join, 0
            engine = base(*args) if label == "original" else make(base, *args)
            current = list(items)
            for step, (i, j) in enumerate(requests):
                if name == "edit" and step:
                    pos = i if step % 2 else j - 1
                    current[pos] += 1
                    engine.replace(((pos, current[pos]),))
                assert engine.query(i, j) == (0, sum(current[i:j]))
            print(name, len(requests), label, m.visits, m.calls, m.joins)


def main(path):
    spec = spec_from_file_location("original", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, width in ((0, 1), (1, 128), (11, 1), (47, 7), (137, 32),
                         (383, 64), (579, 128), (212, 1024)):
            for states in (1, 5):
                exercise(base, seed, n, width, states)
    large(base)
    boundary_edits(base)
    pressure(base)
    compare_work(base)
    print("checks passed")


if __name__ == "__main__":
    main(sys.argv[1])

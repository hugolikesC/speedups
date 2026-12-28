"""Differential tests and callback counts. Pass the original interval.py path."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value observed")

    __setattr__ = __eq__ = __lt__ = __bool__ = __iter__ = forbidden


def stress(base, width, states, seed):
    rng = Random(seed)
    n = 83
    items = tuple(Opaque(i % 11 - 5) for i in range(n))
    current = list(items)
    unit = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        trace = []
        for i, box in enumerate(piece, offset):
            trace.append((i, state, box.value))
            state = (state * 3 + box.value + i) % states
        return state, Opaque(tuple(trace))

    def join(a, b):
        return Opaque(a.value + b.value)

    def fresh():
        return make(base, items, scan, join, unit, width=width, states=states)

    engine, other = fresh(), fresh()
    saved = []

    def verify(pair, slots, start):
        state, expected = start, []
        for j in slots:
            x = current[j].value
            expected.append((j, state, x))
            state = (3 * state + j + x) % states
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and pair[0] == state
        assert type(pair[1]) is Opaque and pair[1].value == tuple(expected)
        if not expected:
            assert pair[1] is unit
        saved.append((pair[1], tuple(expected)))

    untouched = other.query(0, n)
    for step in range(260):
        state = rng.randrange(states)
        if step in (87, 193):
            assert engine.clear() is None
        if step % 23 == 22:
            i = rng.randrange(n)
            batch = ((i, Opaque(12)), (0, current[0]), (i, Opaque(-3)),
                     (n - 1, Opaque(step)))
            assert engine.replace(batch) is None
            for j, box in batch:
                current[j] = box
        if step == 143:
            batch = tuple((i, Opaque(i % 5)) for i in range(n))
            assert engine.replace(batch) is None
            current[:] = [x for _, x in batch]
        assert engine.replace(()) is None
        i = rng.randrange(n)
        count = rng.randrange(26)
        verify(engine.repeat(i, count, state), [i] * count, state)
        if step % 5 == 0:
            lo, hi = 0, n
        else:
            lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        verify(engine.query(lo, hi, state), range(lo, hi), state)
        verify(engine.query(hi, hi, state), (), state)
    assert other.query(0, n)[1].value == untouched[1].value
    assert engine.clear() is None
    del engine, other
    assert all(value.value == expected for value, expected in saved)


def powers(base):
    # A summary retains the first and last input states, plus the path length.
    def scan(items, offset, state):
        first = state
        for i, item in enumerate(items, offset):
            last = state
            state = (state + i + item) % 13
        return state, (first, last, len(items))

    def join(a, b):
        if a is None or b is None:
            return b if a is None else a
        return a[0], b[1], a[2] + b[2]

    obj = make(base, (3, 9), scan, join, None, width=1, states=13)
    for val in (9, 12, -5):
        assert obj.replace(((1, 4), (1, val))) is None
        for count in (0, 1, 2, 3, 257, 1 << 62, (1 << 63) - 1):
            for s in range(13):
                end = (s + (val + 1) * count) % 13
                last = (end - val - 1) % 13
                want = (s, last, count) if count else None
                assert obj.repeat(1, count, s) == (end, want)
    assert make(base, (), scan, join, None).query(0, 0) == (0, None)


def boundaries(base):
    # A genuine None contribution is distinct from a missing cache entry.
    def combine(a, b):
        return (a or ()) + (b or ()) or None

    def scan(piece, offset, state):
        assert piece
        return state, tuple(i for i, x in enumerate(piece, offset) if x) or None

    for width in (1, 12, 23):
        data = tuple(i % 11 == 0 for i in range(65))
        index = make(base, data, scan, combine, None, width=width)
        for changed in (False, True):
            if changed:
                index.replace(((64, True), (1, True), (1, False)))
                data = data[:-1] + (True,)
            for hi in range(len(data) + 1):
                for lo in range(hi + 1):
                    want = tuple(i for i in range(lo, hi) if data[i]) or None
                    assert index.query(lo, hi) == (0, want)


def trial(factory, intervals):
    calls = positions = joins = 0

    def scan(items, offset, state):
        nonlocal calls, positions
        calls += 1
        positions += len(items)
        return state, sum(items)

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    engine = factory(tuple(range(8192)), scan, join, 0, width=128)
    checkpoints = []
    for i, (lo, hi) in enumerate(intervals, 1):
        actual = engine.query(lo, hi)
        assert actual == (0, (lo + hi - 1) * (hi - lo) // 2)
        if i in (1, len(intervals)):
            checkpoints.append((calls, positions, joins))
    return checkpoints


def main(path):
    spec = spec_from_file_location("original", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for width in (1, 3, 9, 19, 32, 128):
        for states in (1, 7):
            for seed in (1, 2):
                stress(base, width, states, seed)
    powers(base)
    boundaries(base)
    for name, queries in (
        ("paired", [(960 + 3*i, 6273 + 5*j) for i in range(32) for j in range(32)]),
        ("moving", [(448 + i, 2651 + i + i % 7) for i in range(512)]),
        ("cold", [(1024*i + 21, 1024*i + 854) for i in range(8)]),
        ("abandoned", [(13, 8129), (35, 8143)]),
    ):
        print(name, len(queries), "original", trial(base, queries))
        print(name, len(queries), "candidate", trial(lambda *a, **k: make(base, *a, **k), queries))
    print("Checks passed")


if __name__ == "__main__":
    main(sys.argv[1])

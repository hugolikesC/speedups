"""Run with python3 -B check.py path/to/interval.py."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Only the callbacks and the test oracle may use the payload."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("invalid operation on an opaque value")

    __setattr__ = __eq__ = __lt__ = __bool__ = __repr__ = forbidden


def trace_test(base, seed, states, width, length):
    rng = Random(seed)
    items = [Box(rng.randrange(-8, 10)) for _ in range(length)]

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        seq = []
        for i, item in enumerate(piece, offset):
            seq.append((i, state, item.value))
            state = (state * (1 + i % 3) + item.value + 2 * i) % states
        return state, Box(tuple(seq))

    def join(a, b):
        return Box(a.value + b.value)

    identity = Box(())
    engine = make(base, tuple(items), scan, join, identity, width=width, states=states)
    saved = []

    def verify(result, indices, q):
        seq = []
        for i in indices:
            v = items[i].value
            seq.append((i, q, v))
            q = ((i % 3 + 1) * q + 2 * i + v) % states
        assert type(result) is tuple and len(result) == 2
        assert type(result[0]) is int and type(result[1]) is Box
        assert result[0] == q and result[1].value == tuple(seq)
        if not seq:
            assert result[1] is identity
        saved.append((result, q, tuple(seq)))

    for turn in range(200):
        q = rng.randrange(states)
        if turn % 61 == 60:
            assert engine.clear() is None
        if length and turn % 9 == 8:
            i = rng.randrange(length)
            edits = [(i, Box(-9)), (i, Box(11))]
            if turn % 5 == 0:
                edits.extend((k, Box(rng.randrange(9))) for k in range(length))
            assert engine.replace(tuple(edits)) is None
            for i, v in edits:
                items[i] = v
        if length and turn % 4 == 1:
            i = rng.randrange(length)
            count = rng.randrange(86)
            verify(engine.repeat(i, count, q), [i] * count, q)
        if turn % 7 == 0:
            lo, hi = 0, length
        elif turn % 3:
            lo = rng.randrange(1 + length // 3)
            hi = length - rng.randrange(1 + length // 3)
        else:
            lo = rng.randrange(length + 1)
            hi = rng.randrange(lo, length + 1)
        answer = engine.query(lo, hi, q)
        verify(answer, range(lo, hi), q)
        assert engine.replace(()) is None
        if length:
            assert engine.replace(((0, items[0]),)) is None
        verify(engine.query(lo, hi, q), range(lo, hi), q)
    del engine
    for result, q, seq in saved:
        assert result[0] == q and result[1].value == seq


def power_test(base):
    # A noncommutative first/last summary has bounded size at every count.
    def scan(piece, offset, q):
        first = (offset, q)
        for i, v in enumerate(piece, offset):
            last = (i, q)
            q = (q + v + i) % 13
        return q, (len(piece), first, last)

    def join(a, b):
        if a is None:
            return b
        if b is None:
            return a
        return a[0] + b[0], a[1], b[2]

    e = make(base, (1, 2, 5), scan, join, None, width=1, states=13)
    held = []
    for v in (5, 11, 4):
        assert e.replace(((2, 6), (2, v))) is None
        for count in (0, 1, 2, 3, 129, 254, 255, 255, 2**61, 10**12 + 17, 2**63 - 1):
            for q in (0, 1, 12):
                step = v + 2
                last = (q + (count - 1) * step) % 13
                end = (q + count * step) % 13
                body = (count, (2, q), (2, last)) if count else None
                got = e.repeat(2, count, q)
                assert got == (end, body)
                held.append((got, (end, body)))
    assert e.clear() is None
    assert all(a == b for a, b in held)


def eviction_test(base):
    # Null contributions are legitimate. Fill both bounded stores while a
    # separate instance observes only its own replacements.
    a = make(base, (None,) * 37, lambda p, i, q: ((q + len(p)) % 5000, None),
             lambda a, b: None, None, width=7, states=5000)
    b = make(base, (1,) * 100, lambda p, i, q: (q, sum(p)),
             lambda x, y: x + y, 0)
    for q in range(2400):
        assert a.query(1, 36, q) == ((q + 35) % 5000, None)
        if q < 100:
            assert b.repeat(q, 2**60 + 1) == (0, 2**60 + 1)
            assert b.replace(((q, 2),)) is None
            assert b.repeat(q, 2**60 + 1) == (0, 2**61 + 2)
    assert b.query(0, 100) == (0, 200)


def work(base, ranges):
    items = tuple(range(4099))
    counts = [0, 0, 0]

    def scan(piece, offset, q):
        counts[0] += 1
        counts[1] += len(piece)
        return q, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    results = []
    for factory in (base, lambda *args, **kw: make(base, *args, **kw)):
        counts[:] = [0, 0, 0]
        engine = factory(items, scan, join, 0, width=64)
        for lo, hi in ranges:
            got = engine.query(lo, hi)
            assert got == (0, sum(items[lo:hi]))
        results.append(tuple(counts))
    return results


def main(path):
    source = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(source)
    source.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for states in (1, 7):
            for width, size in ((1, 0), (1, 1), (1, 19), (7, 65), (20, 127), (128, 197)):
                trace_test(base, seed, states, width, size)
    power_test(base)
    eviction_test(base)
    print("Scanner calls, scanned positions and joins for original then candidate")
    grids = [(1701 + i, 2301 + j) for i in range(16) for j in range(16)]
    outward = [(1792 - i, 2240 + i) for i in range(96)]
    disjoint = [(i, i + 64) for i in range(0, 4096, 64)]
    for label, stream in (("grid", grids), ("outward", outward), ("disjoint", disjoint)):
        print(label, len(stream), work(base, stream))
    print("All interval checks passed")


if __name__ == "__main__":
    main(argv[1])

"""Differential checks. Supply the trusted interval.py as the first argument."""

from importlib.util import module_from_spec, spec_from_file_location
from operator import add
from random import Random
import sys

from candidate import make


class Box:
    """Only the application can interpret the value."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def __setattr__(self, *args):
        raise AssertionError("mutation")

    def __eq__(self, other):
        raise AssertionError("opaque comparison")

    def __bool__(self):
        raise AssertionError("opaque truth test")


def ordered(base, seed, states, width):
    rng = Random(seed)
    n = 283
    data = [Box(i % 11) for i in range(n)]
    original = tuple(data)
    empty = Box(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        records = []
        for p, item in enumerate(piece, offset):
            records.append((p, q, item.value))
            q = (q * 3 + p + item.value) % states
        return q, Box(tuple(records))

    def join(left, right):
        return Box(left.value + right.value)

    engines = (base(original, scan, join, empty, width=width, states=states),
               make(base, original, scan, join, empty, width=width, states=states))
    kept = []

    def check(method, a, b, state):
        positions = range(a, b) if method == "query" else (a,) * b
        q = state
        trace = []
        for p in positions:
            number = data[p].value
            trace.append((p, q, number))
            q = (p + number + 3 * q) % states
        for engine in engines:
            pair = getattr(engine, method)(a, b, state)
            assert type(pair) is tuple and len(pair) == 2
            assert type(pair[0]) is int and pair[0] == q and type(pair[1]) is Box
            assert pair[1].value == tuple(trace)
            if not trace:
                assert pair[1] is empty
            kept.append((pair, q, tuple(trace)))

    def edit(batch):
        for engine in engines:
            assert engine.replace(batch) is None
        for i, value in batch:
            data[i] = value

    # Mixed incoming states on an edited, unaligned interval with a clipped end.
    for r in range(8):
        check("query", 5, n - 3, r % states)
        check("repeat", 41, 11, r % states)
        edit(((41, Box(11)), (42, Box(r)), (41, Box(3 * r))))
        check("query", 5, n - 3, r % states)
        check("repeat", 41, 11, r % states)
    edit(tuple((i, Box(i)) for i in range(0, n, 11)))
    edit(((0, data[0]),))
    edit(())
    for j in range(85):
        a, b = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        state = rng.randrange(states)
        check("query", a, b, state)
        check("query", 0, n, state)
        check("repeat", rng.randrange(n), rng.randrange(19), state)
        if j % 4 == 0:
            edit(tuple((rng.randrange(n), Box(rng.randrange(47))) for _ in range(j % 7)))
        if j % 13 == 0:
            for engine in engines:
                assert engine.clear() is None
    check("query", n, n, states - 1)
    check("repeat", n - 1, 0, 0)
    assert all(x.value == i % 11 for i, x in enumerate(original))
    del engine, engines
    for pair, state, trace in kept:
        assert pair[0] == state and pair[1].value == trace


def repetition(base):
    def scan(piece, offset, q):
        total = 0
        for i, value in enumerate(piece, offset):
            total += (i + 1) * value + q
            q = (q + 1) % 3
        return q, total

    first = make(base, (7, -4), scan, add, 0, states=3)
    second = make(base, (7, -4), scan, add, 0, states=3)
    huge = (1 << 63) - 1
    old = first.repeat(1, huge, 1)
    for count in (0, 1, 2, 3, 31, 256, 10**12, huge):
        for q in range(3):
            cycles, extra = divmod(count, 3)
            increments = cycles * 3 + sum((q + i) % 3 for i in range(extra))
            for engine, value in ((first, 5), (second, -4)):
                if engine is first:
                    assert engine.replace(((1, -8), (1, value))) is None
                answer = engine.repeat(1, count, q)
                assert answer == ((q + count) % 3, 2 * value * count + increments)
                assert all(type(x) is int for x in answer)
    first.clear()
    del first, second
    assert old == (2, -8 * huge + huge)

    # Exceed the aggregate power budget with small, constant-size replies.
    engine = make(base, tuple(range(150)), lambda part, i, q: (q, sum(part)), add, 0)
    for i in range(150):
        assert engine.repeat(i, huge) == (0, i * huge)


def boundaries(base):
    def silent(piece, start, q):
        assert type(piece) is tuple and piece
        return (q + len(piece)) % 2, None

    for n in (0, 1, 15, 16, 17, 31, 32, 33, 64, 65):
        engine = make(base, (None,) * n, silent, lambda a, b: None, None,
                      width=1, states=2)
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                assert engine.query(lo, hi, 1) == ((hi - lo + 1) % 2, None)
        if n:
            assert engine.repeat(0, 29, 1) == (0, None)


def counts(base):
    def run(factory, n, operations, width):
        work = [0, 0, 0]

        def scan(part, lo, q):
            work[0] += 1
            work[1] += len(part)
            return q, sum(part)

        def join(x, y):
            work[2] += 1
            return x + y

        items = list(range(n))
        engine = factory(tuple(items), scan, join, 0, width=width)
        for op, a, b in operations:
            if op == "read":
                assert engine.query(a, b) == (0, sum(items[a:b]))
            elif op == "repeat":
                assert engine.repeat(a, b) == (0, b * items[a])
            else:
                items[a] = b
                assert engine.replace(((a, b),)) is None
        return tuple(work)

    def candidate(*args, **kw):
        return make(base, *args, **kw)

    windows = [("read", a, b) for a in range(40, 52) for b in range(152, 164)]
    disjoint = [("read", 112 * i, 112 * (i + 1)) for i in range(80)]
    edits = [("read", 1, 511)]
    for i in range(9):
        edits.extend((("write", 144, -i), ("read", 1, 511)))
    for label, n, width, queries, baseline, proposed in (
        ("cross", 256, 128, windows, (144, 16128, 0), (24, 1344, 144)),
        ("replay", 256, 128, windows * 2, (288, 32256, 0), (24, 1344, 144)),
        ("disjoint", 8960, 128, disjoint, (80, 8960, 0), (96, 8960, 16)),
        ("switch", 8960, 128, disjoint + windows, (224, 25088, 0), (120, 10304, 160)),
        ("powers", 2, 128, [("repeat", 1, 37)] * 100, (1, 1, 205), (1, 1, 7)),
        ("edits", 512, 32, edits, (41, 1772, 87), (28, 1276, 50)),
    ):
        original = run(base, n, queries, width)
        changed = run(candidate, n, queries, width)
        print(label, len(queries), original, changed)
        assert original == baseline and changed == proposed


if __name__ == "__main__":
    spec = spec_from_file_location("interval", sys.argv[1])
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    interval = module.Interval
    ordered(interval, 1, 1, 17)
    ordered(interval, 2, 5, 32)
    repetition(interval)
    boundaries(interval)
    counts(interval)
    print("OK")

"""Differential and work-count checks. Supply interval.py as argv[1]."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        self.value = value

    def forbidden(self, *args):
        raise AssertionError("opaque payload inspected")

    __eq__ = __lt__ = __bool__ = __iter__ = __repr__ = forbidden


def exercise(base, n, width, states, seed):
    rng = Random(seed)

    def draw(end):
        return int(rng.random() * end)

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        log = []
        for pos, token in enumerate(piece, offset):
            x = token.value
            log.append((q, pos, x))
            q = ((x + 1) * q + 3 * pos + x) % states
        return q, Opaque(tuple(log))

    def join(left, right):
        return Opaque(left.value + right.value)

    items = tuple(Opaque(draw(11)) for _ in range(n))
    rows = list(items)
    args = (items, scan, join, Opaque(()))
    subject = make(base, *args, width=width, states=states)
    original = base(*args, width=width, states=states)
    saved = []

    def test(op, a, b, q, save=False):
        indices = range(a, b) if op == "query" else (a,) * b
        state = q
        tokens = []
        for pos in indices:
            x = rows[pos].value
            tokens.append((state, pos, x))
            state = (state + x * (state + 1) + pos * 3) % states
        expected = (state, tuple(tokens))
        for obj in (subject, original):
            actual = getattr(obj, op)(a, b, q)
            assert type(actual) is tuple and len(actual) == 2
            assert type(actual[0]) is int and type(actual[1]) is Opaque
            assert (actual[0], actual[1].value) == expected
            if save:
                saved.append((actual, expected))

    def patch(edits):
        for obj in (subject, original):
            assert obj.replace(edits) is None
        for i, x in edits:
            rows[i] = x

    patch(())
    test("query", 0, n, states - 1, True)
    if n:
        test("repeat", n - 1, states + 5, states - 1, True)
        for end in range(n + 1):
            test("query", 0, end, 0)
        patch(((n - 1, Opaque(4)), (n - 1, Opaque(6))))
        test("query", 0, n, 0, True)
        test("repeat", n - 1, states + 5, states - 1, True)
        for start in range(n + 1):
            for end in range(start, n + 1):
                test("query", start, end, (end + start) % states)
        for i in range(180):
            q = draw(states)
            kind = draw(12)
            if kind == 0:
                assert subject.clear() is original.clear() is None
            elif kind <= 2:
                patch(tuple((draw(n), Opaque(draw(9))) for _ in range(draw(8))))
            elif kind <= 7:
                test("repeat", draw(n), draw(100), q, i % 8 == 0)
            else:
                a, b = sorted((draw(n + 1), draw(n + 1)))
                test("query", a, b, q, i % 9 == 0)
        patch(tuple(enumerate(items)))
        test("query", 0, n, 0)
    del subject, original
    for answer, expected in saved:
        assert (answer[0], answer[1].value) == expected


def orbit(base, candidate):
    # Noncommutative ordered moments of the emitted state sequence.
    counts = [0, 0]
    size = 127
    length = (1 << 62) - 1

    def scan(piece, offset, q):
        counts[0] += 1
        assert len(piece) == 1 and offset == 0
        return (q + 1) % size, (1, q, 0)

    def join(a, b):
        counts[1] += 1
        return a[0] + b[0], a[1] + b[1], a[2] + b[2] + a[0] * b[1]

    args = ((Opaque(0),), scan, join, (0, 0, 0))
    obj = make(base, *args, states=size) if candidate else base(*args, states=size)
    for q in range(size):
        count = length - q
        turns, tail = divmod(count, size)
        seq = [(q+i) % size for i in range(size)]
        moment = sum(i*x for i, x in enumerate(seq))
        expected = turns * moment + size * turns * (turns - 1) // 2 * sum(seq)
        expected += sum((size*turns+i)*x for i, x in enumerate(seq[:tail]))
        assert obj.repeat(0, count, q) == (
            (q+count) % size, (count, turns * sum(seq) + sum(seq[:tail]), expected))
        if q == 0:
            cold = tuple(counts)
    return cold, tuple(counts)


def convergence(base):
    # Each item overwrites the state, but the incoming state affects cost.
    data = tuple(i % 64 for i in range(1024))
    seen = []

    def scan(piece, offset, state):
        seen.append(len(piece))
        return piece[-1], state + sum(piece) - piece[-1]

    engine = make(base, data, scan, lambda a, b: a + b, 0, width=16, states=64)
    for q in range(64):
        assert engine.query(0, len(data), q) == (data[-1], q + sum(data[:-1]))
    assert sum(seen) == 2 * len(data) + 62 * 16
    print("converging range, input items vs direct", sum(seen), 64 * len(data))


def eviction(base):
    # Distinct offsets exhaust both the exact memo and the step budget.
    def scan(piece, offset, state):
        return 0, sum(x + i for i, x in enumerate(piece, offset))

    data = tuple(range(4100))
    e = make(base, data, scan, lambda a, b: a + b, 0)
    for i in range(len(data)):
        assert e.repeat(i, 2) == (0, 4 * i)
    assert e.repeat(1, 2) == (0, 4)
    assert e.replace(((1, -3),)) is None
    assert e.repeat(1, 2) == (0, -4)
    assert e.repeat(1, (1 << 63) - 1) == (0, -2 * ((1 << 63) - 1))


def adverse(base):
    counts = [0, 0, 0]

    def scan(piece, offset, state):
        counts[0] += 1
        counts[1] += len(piece)
        return state, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    data = tuple(range(512))
    engine = make(base, data, scan, join, 0, width=32)
    for end in (512, 511):
        assert engine.query(0, end) == (0, sum(data[:end]))
    assert counts == [17, 1023, 15]
    print("cold pair, scans / input items / joins", counts)


def main(path):
    source = spec_from_file_location("original_interval", path)
    module = module_from_spec(source)
    source.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, width, states in ((0, 3, 2), (1, 1, 1), (7, 1, 9), (19, 3, 1),
                                 (40, 4, 7), (49, 5, 1), (27, 2, 101)):
            exercise(base, n, width, states, seed)
    print("orbit, cold and cumulative (scans, joins)")
    print("reference", orbit(base, False))
    print("candidate", orbit(base, True))
    convergence(base)
    eviction(base)
    adverse(base)
    print("ok")


if __name__ == "__main__":
    if not __debug__ or len(argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/interval.py")
    main(argv[1])

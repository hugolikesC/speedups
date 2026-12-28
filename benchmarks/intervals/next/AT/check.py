"""Pass the path of the reference interval.py as the sole argument."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Box:
    """Only the callbacks and the oracle may observe the contained value."""
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value observed or mutated")

    __setattr__ = __bool__ = __lt__ = __eq__ = __repr__ = forbidden


def differential(base, seed):
    rng = Random(seed)
    for states in (1, 5):
        def scan(piece, at, q):
            assert type(piece) is tuple and piece
            trace = []
            for pos, item in enumerate(piece, at):
                trace.append((pos, item.value, q))
                q = (3 * q + pos + item.value) % states
            return q, Box(tuple(trace))

        def join(a, b):
            return Box(a.value + b.value)

        identity = Box(())
        for n, width in ((0, 1), (1, 8), (11, 1), (32, 3), (53, 4), (98, 7)):
            initial = tuple(Box(i) for i in range(n))
            data = list(initial)
            engine = make(base, initial, scan, join, identity, width=width, states=states)
            ref = base(initial, scan, join, identity, width=width, states=states)
            saved = []

            def validate(method, start, arg, q):
                trace = []
                expected = q
                positions = range(start, arg) if method == "query" else (start,) * arg
                for pos in positions:
                    value = data[pos].value
                    trace.append((pos, value, expected))
                    expected = (3 * expected + value + pos) % states
                for obj in (engine, ref):
                    answer = getattr(obj, method)(start, arg, q)
                    assert type(answer) is tuple and len(answer) == 2
                    assert type(answer[0]) is int and answer[0] == expected
                    assert type(answer[1]) is Box and answer[1].value == tuple(trace)
                    if not trace:
                        assert answer[1] is identity
                    if obj is engine:
                        saved.append((answer, expected, tuple(trace)))

            assert engine.replace(()) is None
            for q in range(states):
                validate("query", 0, n, q)
            if n <= 32:
                for a in range(n + 1):
                    for b in range(a, n + 1):
                        validate("query", a, b, rng.randrange(states))
            for _ in range(180 if n else 0):
                event = rng.randrange(10)
                if event == 0:
                    assert engine.clear() is None and ref.clear() is None
                elif event <= 3:
                    i = rng.randrange(n)
                    writes = [(rng.randrange(n), Box(rng.randrange(-80, 80)))
                              for _ in range(rng.randrange(10))]
                    writes.extend(((i, data[i]), (i, Box(-i - 1))))
                    batch = tuple(writes)
                    for obj in (engine, ref):
                        assert obj.replace(batch) is None
                    for pos, value in batch:
                        data[pos] = value
                elif event == 4:
                    validate("repeat", rng.randrange(n), rng.randrange(50), rng.randrange(states))
                elif event <= 6:
                    validate("query", 0, n, rng.randrange(states))
                else:
                    a = rng.randrange(n + 1)
                    b = rng.randrange(a, n + 1)
                    validate("query", a, b, rng.randrange(states))
            validate("query", 0, n, 0)
            assert tuple(x.value for x in initial) == tuple(range(n))
            del ref, engine
            assert all(ans[0] == q and ans[1].value == v for ans, q, v in saved)


def repeats(base):
    def scan(piece, offset, q):
        total = 0
        for i, x in enumerate(piece, offset):
            total += (x + i) * (q + 1)
            q = (q + 1) % 7
        return q, total

    items = (9, -30, 2)
    candidate = make(base, items, scan, int.__add__, 0, width=1, states=7)
    ref = base(items, scan, int.__add__, 0, width=1, states=7)
    untouched = make(base, items, scan, int.__add__, 0, width=1, states=7)
    data = list(items)
    counts = (0, 1, 2, 5, 31, 128, 10**12 + 3, (1 << 63) - 1)
    for writes in ((), ((2, 9),), ((1, 5), (0, 4), (1, -800)), ()):
        if not writes:
            candidate.clear()
            ref.clear()
        candidate.replace(writes)
        ref.replace(writes)
        for i, x in writes:
            data[i] = x
        for n in counts:
            for i, x in enumerate(data):
                for q in range(7):
                    scale = (n // 7) * 28 + sum(1 + (q + j) % 7 for j in range(n % 7))
                    expected = ((q + n) % 7, (x + i) * scale)
                    assert candidate.repeat(i, n, q) == ref.repeat(i, n, q) == expected
    assert untouched.repeat(1, 2) == (2, -87)


def pressure(base):
    def scan(piece, offset, state):
        return (state + len(piece)) % 23, sum(piece)

    items = tuple(range(400))
    obj = make(base, items, scan, int.__add__, 0, width=1, states=23)
    for state in range(23):
        assert obj.query(0, 400, state) == ((state + 400) % 23, sum(items))
    for i in range(160):
        assert obj.repeat(i, 9, 17) == (3, i * 9)
        assert obj.query(i, i + 3) == (3, 3 * (i + 1))
    obj.replace(tuple((i, -i) for i in range(150)))
    assert obj.query(149, 152) == (3, -149 + 150 + 151)
    assert obj.query(152, 155) == (3, 459)
    assert obj.repeat(149, 9, 17) == (3, -149 * 9)
    assert obj.query(0, 400, 0) == (9, sum(items) - 2 * sum(range(150)))


def counts(base, control, mode):
    work = [0, 0]

    def scan(piece, offset, q):
        work[0] += len(piece)
        return q, min(piece, key=lambda item: item.value)

    def join(a, b):
        work[1] += 1
        return b if a is None or (b is not None and a.value > b.value) else a

    data = tuple(Box(i) for i in range(4096))
    if control:
        obj = base(data, scan, join, None, width=16)
    else:
        obj = make(base, data, scan, join, None, width=16)
    obj.query(0, 2048)
    saved = obj.query(0, 4096)
    work[:] = [0, 0]
    if mode == "churn":
        edits = tuple((i, Box(-1 - i)) for i in range(0, 4096, 32))
        expected = -4065
    else:
        positions = range(4096) if mode == "dense" else range(16, 4096, 128)
        edits = tuple((i, Box(10000 - i)) for i in positions)
        expected = 5905 if mode == "dense" else 0
    obj.replace(edits[::2])
    obj.replace(edits[1::2])
    current = obj.query(0, 4096)
    assert current[1].value == expected
    assert saved[1] is data[0]
    return tuple(work)


def boundaries(base, control):
    scanned = []

    def scan(piece, offset, q):
        scanned.append(len(piece))
        value = 0
        for x in piece:
            value += x + q
            q ^= x & 1
        return q, value

    data = (0,) * 4096
    obj = (base(data, scan, int.__add__, 0, states=2) if control else
           make(base, data, scan, int.__add__, 0, states=2))
    obj.query(1, 2048)
    saved = obj.query(1, 4095)
    work = []
    for edits, expected in (
            (((512, 2), (3200, 4)), (0, 6)),
            (((3200, 1),), (1, 3 + 4095 - 3201)),
            (((0, 7),), (1, 3 + 4095 - 3201)),
            (((4094, 3),), (0, 6 + 4095 - 3201))):
        scanned.clear()
        obj.replace(edits)
        assert obj.query(1, 4095) == expected
        work.append(sum(scanned))
    assert saved == (0, 0)
    return work


def main(path):
    spec = spec_from_file_location("reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        differential(base, seed)
    repeats(base)
    pressure(base)
    for mode in ("scattered", "churn", "dense"):
        print(mode, "(scanned items, joins)", "original", counts(base, True, mode),
              "candidate", counts(base, False, mode))
    print("edge scans including interior", boundaries(base, True), boundaries(base, False))
    print("checks passed")


if __name__ == "__main__":
    main(argv[1])

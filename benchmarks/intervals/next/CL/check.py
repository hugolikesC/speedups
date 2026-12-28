"""Usage: python3 -B check.py path/to/interval.py"""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
from sys import argv

from candidate import make


class Opaque:
    __slots__ = ("value",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("opaque value used outside a callback")

    __eq__ = __lt__ = __bool__ = __iter__ = __setattr__ = forbidden


def ordered(base, seed, width, states):
    rng = Random(seed)
    identity = Opaque(())

    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        tokens = []
        for i, item in enumerate(piece, offset):
            tokens.append((i, state, item.value))
            state = (3 * state + i + item.value) % states
        return state, Opaque(tuple(tokens))

    def join(a, b):
        return Opaque(a.value + b.value)

    n = 77
    data = [Opaque(i % 11) for i in range(n)]
    items = tuple(data)
    engines = (base(items, scan, join, identity, width=width, states=states),
               make(base, items, scan, join, identity, width=width, states=states))
    saved = []

    def test(method, start, end, state):
        positions = range(start, end) if method == "query" else [start] * end
        s = state
        expected = []
        for i in positions:
            value = data[i].value
            expected.append((i, s, value))
            s = (s * 3 + value + i) % states
        for obj in engines:
            reply = getattr(obj, method)(start, end, state)
            assert type(reply) is tuple and len(reply) == 2
            stop, result = reply
            assert type(stop) is int and stop == s and type(result) is Opaque
            assert result.value == tuple(expected)
            if not positions:
                assert result is identity
            if rng.randrange(8) == 0:
                saved.append((reply, s, tuple(expected)))

    def update(edits):
        for obj in engines:
            assert obj.replace(edits) is None
        for i, value in edits:
            data[i] = value

    # Exercise cuts, changed incoming states, duplicates and clipped pages.
    test("query", 0, n, 0)
    for j in range(7):
        update(((n - 1, Opaque(j)), (4, Opaque(81)), (4, Opaque(j + 1))))
        test("query", 0, n, j % states)
        test("query", 1, n - 1, j % states)
        test("repeat", 4, 17, j % states)
    for j, i in enumerate((29, 30, 29, 28, 30, 29, 28, 40, 29, 29)):
        update(((i, Opaque(-j)),))
        test("query", 0, n, 0)
        test("query", 12, 74, j % states)
        test("query", 0, n, 0)
    for j in range(160):
        s = rng.randrange(states)
        if j % 31 == 0:
            for obj in engines:
                assert obj.clear() is None
        if j % 3 == 0:
            update(tuple((rng.randrange(n), Opaque(rng.randrange(11)))
                         for _ in range(rng.randrange(10))))
            if j % 6 == 0:
                update(((4, data[4]), (n - 1, Opaque(-j))))
        if j % 4 == 0:
            test("repeat", rng.randrange(n), rng.randrange(54), s)
        elif j % 4 == 1:
            test("query", 0, n, s)
        else:
            lo = rng.randrange(n + 1)
            test("query", lo, rng.randrange(lo, n + 1), s)
    del engines
    for (stop, result), s, tokens in saved:
        assert stop == s and result.value == tokens
    assert all(item.value == i % 11 for i, item in enumerate(items))


def powers(base):
    # A noncommutative summary retaining the first and last incoming states.
    def scan(piece, offset, s):
        start = s
        for i, x in enumerate(piece, offset):
            last = s
            s = (s + x + i) % 11
        return s, (len(piece), start, last)

    def join(a, b):
        if a is None:
            return b
        if b is None:
            return a
        return (a[0] + b[0], a[1], b[2])

    items = (2, 3, 4)
    engines = (base(items, scan, join, None, states=11),
               make(base, items, scan, join, None, states=11))
    for delta in (4, 11, -3):
        for obj in engines:
            obj.replace(((1, 0), (1, delta - 1)))
            for start in (0, 4, 10):
                for n in (0, 1, 2, 5, 71, 2**42 + 7, 2**63 - 1):
                    summary = (n, start, (start + (n - 1) * delta) % 11) if n else None
                    assert obj.repeat(1, n, start) == ((start + n * delta) % 11, summary)


def boundaries(base):
    def scan(piece, offset, state):
        return state, next((x for x in piece if x.value), None)

    def join(a, b):
        return b if a is None else a

    empty = make(base, (), scan, join, None)
    assert empty.query(0, 0) == (0, None)
    assert empty.replace(()) is None and empty.clear() is None
    data = [Opaque(0) for _ in range(35)]
    other = make(base, tuple(data), scan, join, None, width=4)
    view = make(base, tuple(data), scan, join, None, width=4)
    for index, value in ((0, 0), (32, 1), (18, 2), (9, 3), (18, 0), (9, 0), (32, 0)):
        data[index] = Opaque(value)
        view.replace(((index, data[index]),))
        for lo in range(36):
            for hi in range(lo, 36):
                stop, actual = view.query(lo, hi)
                assert stop == 0 and actual is scan(data[lo:hi], lo, 0)[1]
        assert other.query(0, 35) == (0, None)


def work(base, candidate, pattern):
    counts = [0, 0, 0]

    def scan(piece, offset, state):
        counts[0] += len(piece)
        counts[1] += 1
        return state, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    data = list(range(2048))
    args = tuple(data), scan, join, 0
    obj = make(base, *args, width=32) if candidate else base(*args, width=32)
    assert obj.query(0, len(data)) == (0, sum(data))
    for r in range(8):
        edits = []
        for j in range(64 if pattern == "moving" else 40):
            page = (j * 13) % 64
            offset = 1 + j % 29
            if pattern == "nearby":
                offset += r % 2
            if pattern == "moving":
                offset = (5 * j + 13 * r) % 32
            pos = 32 * page + offset
            data[pos] += 10000
            edits.append((pos, data[pos]))
        obj.replace(tuple(edits))
        assert obj.query(0, len(data)) == (0, sum(data))
    return tuple(counts)


def disjoint(base, candidate):
    visits = 0

    def scan(piece, offset, state):
        nonlocal visits
        visits += len(piece)
        return state, sum(piece)

    data = tuple(range(3072))
    args = data, scan, int.__add__, 0
    obj = make(base, *args, width=16) if candidate else base(*args, width=16)
    for r in range(5):
        if r:
            obj.replace(tuple((i + 62, -r) for i in range(0, len(data), 96)))
        for i in range(0, len(data), 96):
            # The edit and the right edge share a page but never an item.
            assert obj.query(i + 3, i + 51) == (0, sum(data[i + 3:i + 51]))
    return visits


def main(path):
    spec = spec_from_file_location("reference", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for width in (1, 8, 23, 128):
            for states in (1, 5):
                ordered(base, seed, width, states)
    powers(base)
    boundaries(base)
    print("All ordered, replacement, boundary and repetition checks passed")
    print("Pattern, original and candidate (items, scan calls, joins)")
    for pattern in ("fixed", "nearby", "moving"):
        print(pattern, work(base, False, pattern), work(base, True, pattern))
    print("Disjoint item visits", disjoint(base, False), disjoint(base, True))


if __name__ == "__main__":
    main(argv[1])

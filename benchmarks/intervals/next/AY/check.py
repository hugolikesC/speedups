"""Small differential checks and callback accounting. Pass interval.py as argv[1]."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Opaque:
    __slots__ = ("value",)

    def __init__(self, value):
        object.__setattr__(self, "value", value)

    def forbidden(self, *args):
        raise AssertionError("the engine must not inspect or change opaque values")

    __setattr__ = __eq__ = __hash__ = __lt__ = __bool__ = __iter__ = __getitem__ = forbidden


def trace_test(base, seed, n, width, states):
    rand = Random(seed).random

    def pick(limit):
        return int(rand() * limit)

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece and type(offset) is int and type(q) is int
        word = []
        for i, item in enumerate(piece, offset):
            word.append((i, q, item.value))
            q = (q * q + item.value + 2 * i + 1) % states
        return q, Opaque(tuple(word))

    def join(a, b):
        return Opaque(a.value + b.value)

    data = [Opaque(pick(23)) for _ in range(n)]
    ident = Opaque(())
    engine = make(base, tuple(data), scan, join, ident, width=width, states=states)
    saved = []

    def verify(pair, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is Opaque
        assert pair[0] == expected[0] and pair[1].value == expected[1].value
        if not expected[1].value:
            assert pair[1] is ident
        saved.append((pair, expected))

    def query(lo, hi, q):
        expected = scan(tuple(data[lo:hi]), lo, q) if lo < hi else (q, ident)
        verify(engine.query(lo, hi, q), expected)

    def repeat(i, count, q):
        state, value = q, ident
        for _ in range(count):
            state, part = scan((data[i],), i, state)
            value = join(value, part)
        verify(engine.repeat(i, count, q), (state, value))

    def write(edits):
        assert engine.replace(edits) is None
        for i, v in edits:
            data[i] = v

    write(())
    query(0, n, 0)
    if n:
        for i in range(0, n, width):
            write(((i, data[i]), (i, Opaque(1)), (i, Opaque(2))))
            query(0, n, 0)
        for t in range(160):
            q = pick(states)
            if t % 37 == 0:
                assert engine.clear() is None
            elif t % 13 == 0:
                write(tuple((pick(n), Opaque(pick(20))) for _ in range(pick(n + 1))))
            elif t % 3:
                a, b = pick(n + 1), pick(n + 1)
                query(min(a, b), max(a, b), q)
            else:
                repeat(pick(n), pick(45), q)
        for i in range(min(n, 4)):
            for q in range(states):
                for count in (0, 1, 3, 4, 9, 37):
                    repeat(i, count, q)
        write(tuple((i, Opaque(n - i)) for i in range(n)))
        for lo in range(min(n + 1, 12)):
            for hi in range(lo, n + 1):
                query(lo, hi, lo % states)
        query(0, n, 0)
    assert engine.clear() is None
    saved_before = tuple(saved)
    del query, repeat, write, engine
    for actual, expected in saved_before:
        assert actual[0] == expected[0] and actual[1].value == expected[1].value


def compact(base, factory, mode):
    # A word's length, first and last symbols. Joining is noncommutative.
    costs = [0, 0, 0]

    def scan(piece, offset, q):
        costs[0] += 1
        costs[1] += len(piece)
        return (q + len(piece)) % 31, (len(piece), q, (q + len(piece) - 1) % 31)

    def join(a, b):
        costs[2] += 1
        if a is None:
            return b
        if b is None:
            return a
        return a[0] + b[0], a[1], b[2]

    index = factory((None,) * 256, scan, join, None, width=4, states=31)
    requests = []
    if mode == "runs":
        for q in range(31):
            requests.append((q, (1 << 63) - 1, 0))
    elif mode == "aligned":
        for lo in range(4, 68, 4):
            for hi in range(192, 256, 4):
                requests.append((lo % 31, hi - lo, lo))
    else:
        requests = [(q, 160, 6) for q in range(31)]

    for q, count, lo in requests:
        if mode == "runs":
            actual = index.repeat(7, count, q)
        else:
            actual = index.query(lo, lo + count, q)
        expected = ((q + count) % 31, (count, q, (q + count - 1) % 31))
        assert actual == expected
        assert type(actual) is tuple and type(actual[1]) is tuple
        assert all(type(x) is int for x in (actual[0], *actual[1]))
    return tuple(costs)


def corner_cases(base):
    def scan(piece, offset, q):
        return q, next((x for x in piece if x is not None), None)

    def join(a, b):
        return b if a is None else a

    a = make(base, (None,) * 15, scan, join, None, width=1)
    b = make(base, (1,) * 15, scan, join, None, width=1)
    assert a.query(0, 15)[1] is None and a.repeat(3, 20)[1] is None
    assert b.repeat(3, 1 << 50)[1] == 1
    for x in (False, 0, 1, True, None):
        a.replace(((3, 1), (3, x)))
        assert a.query(1, 13)[1] is x and a.repeat(3, 1 << 50)[1] is x
        assert b.query(0, 6)[1] == 1
    assert a.clear() is b.clear() is None


def main(path):
    spec = spec_from_file_location("trusted_interval", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, width, states in ((0, 2, 1), (1, 3, 2), (13, 1, 5),
                                 (47, 4, 1), (35, 3, 9), (55, 8, 7)):
            trace_test(base, seed, n, width, states)
    corner_cases(base)
    print("case | reference and candidate (scan calls, input positions, joins)")
    for mode in ("runs", "aligned", "distinct states"):
        reference = compact(base, base, mode)
        candidate = compact(base, lambda *a, **kw: make(base, *a, **kw), mode)
        print(mode, reference, candidate)
    print("OK")


if __name__ == "__main__":
    main(sys.argv[1])

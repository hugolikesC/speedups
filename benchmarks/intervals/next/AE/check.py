"""Compare opaque ordered transcripts and count callback work on small traces."""

from importlib.util import module_from_spec, spec_from_file_location
from random import Random
import sys

from candidate import make


class Box:
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, data):
        object.__setattr__(self, "data", data)

    def _forbid(self, *args):
        raise AssertionError("opaque value inspected or changed")

    __setattr__ = __eq__ = __lt__ = __iter__ = __bool__ = __repr__ = _forbid


def transcripts(base, size, width, states, seed):
    draw = Random(seed).random

    def pick(n):
        return int(n * draw())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        out = []
        for i, item in enumerate(piece, offset):
            out.append((q, item.data, i))
            q = (q * 3 + item.data + i) % states
        return q, Box(tuple(out))

    def join(left, right):
        if not left.data:
            return right
        if not right.data:
            return left
        return Box(left.data + right.data)

    items = [Box(pick(8)) for _ in range(size)]
    zero = Box(())
    args = tuple(items), scan, join, zero
    ref = base(*args, width=width, states=states)
    other = make(base, *args, width=width, states=states)
    engines = ref, other
    saved = []

    def check(method, a, b, start, take=False):
        indices = range(a, b) if method == "query" else (a,) * b
        expected = []
        q = start
        for i in indices:
            expected.append((q, items[i].data, i))
            q = (3 * q + items[i].data + i) % states
        for e in engines:
            reply = getattr(e, method)(a, b, start)
            assert type(reply) is tuple and len(reply) == 2
            assert type(reply[0]) is int and reply[0] == q
            assert type(reply[1]) is Box and reply[1].data == tuple(expected)
            if not expected:
                assert reply[1] is zero
        if take:
            saved.append((reply, q, tuple(expected)))

    def edit(changes):
        for e in engines:
            assert e.replace(changes) is None
        for i, value in changes:
            items[i] = value

    # Overlapping ranges, non-aligned edges and prefix extensions.
    for i in range(min(32, size // 2)):
        check("query", i, size - (i * 5) % (size // 2), 0)
    for hi in range(size + 1):
        check("query", 0, hi, 0)
    for lo in range(size, -1, -1):
        check("query", lo, size, 0)
    if size:
        for t in range(18):
            p = pick(size)
            edit(((p, Box(1)), (p, Box(t)), (p, items[p]) if t % 3 == 0 else (p, Box(t))))
            check("query", 0, size, 0, True)
        # Several dirty leaves can meet at the same ancestor. Include a
        # dense replacement followed by sparse changes to an unaligned span.
        if size > 8:
            for t in range(8):
                positions = (range(size) if t == 3 else
                             (1, 2, size // 3, size // 2, size - 2, 2))
                edit(tuple((p, Box(pick(35))) for p in positions))
                check("query", 1, size - 1, 0, True)
            for t in range(20):
                edit(((size // 2, Box(t)),))
                check("query", t % 3, size - t % 5, t % states, True)

    for t in range(260):
        choice = pick(10)
        if choice < 4 or not size:
            i, j = sorted((pick(size + 1), pick(size + 1)))
            check("query", i, j, pick(states), t % 8 == 0)
        elif choice < 7:
            check("repeat", pick(min(size, 5)), pick(65), pick(states), t % 8 == 0)
        elif choice < 9:
            edit(tuple((pick(size), Box(pick(20))) for _ in range(pick(10))))
        else:
            for engine in engines:
                assert engine.clear() is None
    for engine in engines:
        engine.clear()
    del other, engines, engine, ref
    for reply, q, expected in saved:
        assert reply[0] == q and reply[1].data == expected


def nulls(base):
    def scan(piece, offset, q):
        return (q + len(piece)) % 5, None

    def join(a, b):
        assert a is b is None
        return None

    obj = make(base, (None,) * 20, scan, join, None, width=1, states=5)
    assert obj.query(1, 12, 4) == (0, None)
    assert obj.query(1, 20, 4) == (3, None)
    assert obj.repeat(3, 0, 1) == (1, None)
    assert obj.repeat(3, 2**63 - 1, 1) == (3, None)
    obj = make(base, (None,) * 21, lambda p, i, s: (0, None), join, None, width=2)
    for i in range(10):
        assert obj.query(i, 21 - i // 2) == (0, None)
    for i in range(5):
        obj.replace(((i, Box(i)),))
        assert obj.query(0, 21) == (0, None)


def long_walks(base):
    # State 0 feeds 1, which feeds the cycle 2, 3, 4, 2.
    def advance(q, steps):
        return q + steps if q + steps < 2 else 2 + (q + steps - 2) % 3

    def scan(piece, offset, q):
        path = tuple(advance(q, i) for i in range(len(piece)))
        return advance(q, len(piece)), (len(path), path[:6], path[-6:])

    def join(x, y):
        return x[0] + y[0], (x[1] + y[1])[:6], (x[2] + y[2])[-6:]

    e = make(base, (None,) * 40, scan, join, (0, (), ()), states=5)
    for index in range(40):
        for q in (3, 0, 1, 4, 2):
            for n in (2**63 - 1 - q, 17, 2, 3, 0, 2**38 + index):
                start = tuple(advance(q, i) for i in range(min(n, 6)))
                end = tuple(advance(q, i) for i in range(max(0, n - 6), n))
                assert e.repeat(index, n, q) == (advance(q, n), (n, start, end))


def work(base, use_new, case):
    counters = [0, 0, 0]
    states = 17 if case == "cycle" else 1

    def scan(piece, offset, q):
        counters[0] += 1
        counters[1] += len(piece)
        return (q + len(piece)) % states, len(piece) + sum(piece)

    def join(a, b):
        counters[2] += 1
        return a + b

    args = ((0,) * 1024, scan, join, 0)
    kw = dict(width=16, states=states)
    obj = make(base, *args, **kw) if use_new else base(*args, **kw)
    if case == "cycle":
        for state in range(states):
            n = (1 << 63) - 1 - state
            assert obj.repeat(7, n, state) == ((state + n) % states, n)
    else:
        for i in range(48):
            extra = 0
            if case == "grow":
                lo, hi = 3, 300 + i * 11
            elif case == "cross":
                lo, hi = 16 * (i % 19), 1024 - 16 * (i % 13)
            elif case == "patch":
                lo, hi = 5, 1007
                obj.replace(((100 + i, 500),))
                extra = (i + 1) * 500
            elif case == "center":
                lo, hi = i, 900 + i
                obj.replace(((512, i + 1),))
                extra = i + 1
            else:
                # Edits outside the requested span must not contaminate it.
                lo, hi = i, 900 + i
                obj.replace(((1023, i + 1),))
            assert obj.query(lo, hi) == (0, hi - lo + extra)
    return tuple(counters)


def main(path):
    spec = spec_from_file_location("baseline", path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        for n, w, states in ((0, 1, 1), (1, 7, 2), (17, 1, 1), (71, 4, 1),
                             (99, 9, 1), (23, 2, 13), (73, 4, 32)):
            transcripts(base, n, w, states, seed)
    nulls(base)
    long_walks(base)
    print("case reference candidate (scan calls, items scanned, joins)")
    for case in ("cycle", "grow", "cross", "patch", "outside", "center"):
        print(case, work(base, False, case), work(base, True, case))
    print("Differential checks passed.")


if __name__ == "__main__":
    main(sys.argv[1])

"""Differential and work-count checks against a reviewed interval.py."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from candidate import make


class Opaque:
    """Immutable, unhashable and accessible only through the test callbacks."""
    __slots__ = ("data",)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, "data", value)

    def reject(self, *args):
        raise AssertionError("Opaque object inspected")

    __getattribute__ = __setattr__ = __delattr__ = reject
    __bool__ = __eq__ = __ne__ = __lt__ = __getitem__ = __iter__ = reject


def read(value):
    return object.__getattribute__(value, "data")


def unpack(pair):
    assert type(pair) is tuple and len(pair) == 2 and type(pair[0]) is int
    assert type(pair[1]) is Opaque
    return pair[0], read(pair[1])


def interleaved(base, n, width, states, seed):
    rng = Random(seed)
    items = [Opaque(i % 7) for i in range(n)]
    zero = Opaque(())

    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        word = []
        for i, atom in enumerate(piece, offset):
            digit = read(atom)
            word.append((i, q, digit))
            q = (q * (digit + 1) + digit + i + 1) % states
        return q, Opaque(tuple(word))

    def join(a, b):
        return Opaque(read(a) + read(b))

    args = tuple(items), scan, join, zero
    engines = (base(*args, width=width, states=states),
               make(base, *args, width=width, states=states))
    saved = []

    def check_query(lo, hi, q):
        want = unpack(scan(tuple(items[lo:hi]), lo, q)) if lo < hi else (q, ())
        for obj in engines:
            got = obj.query(lo, hi, q)
            assert unpack(got) == want, (n, width, states, lo, hi, q)
            if lo == hi:
                assert got[1] is zero
        saved.append((got, want))

    def check_repeat(i, count, q):
        current = q
        word = []
        for _ in range(count):
            current, value = scan((items[i],), i, current)
            word.extend(read(value))
        want = current, tuple(word)
        for obj in engines:
            got = obj.repeat(i, count, q)
            assert unpack(got) == want, (n, width, states, i, count, q)
            if not count:
                assert got[1] is zero
        saved.append((got, want))

    if n <= 11:
        for lo in range(n + 1):
            for hi in range(lo, n + 1):
                check_query(lo, hi, (lo + hi) % states)
    check_query(0, n, 0)
    for turn in range(32):
        if turn % 13 == 0:
            for obj in engines:
                assert obj.clear() is None
        if n:
            i = rng.randrange(n)
            check_repeat(i, rng.randrange(25), rng.randrange(states))
            edits = [(i, items[i]), (i, Opaque(-7)), (i, Opaque(turn))]
            for _ in range(rng.randrange(5)):
                edits.append((rng.randrange(n), Opaque(rng.randrange(-8, 8))))
            if turn % 9 == 1:
                edits.extend((j, Opaque(-j)) for j in range(n))
            for obj in engines:
                assert obj.replace(tuple(edits)) is None
                assert obj.replace(()) is None
            for j, x in edits:
                items[j] = x
            check_repeat(i, turn % 11, rng.randrange(states))
        lo, hi = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        if turn % 2:
            check_query(lo, hi, 0)
        check_query(0, n, rng.randrange(states))
        check_query(lo, hi, 0)
        check_query(0, n, 0)
    assert all(unpack(pair) == want for pair, want in saved)
    return len(saved)


def large_repeats(base):
    # The contribution acts on x by x -> sign*x + shift. Reversing two
    # operations can change the shift, and both signs are used on the cycle.
    states = 19
    zero = Opaque((1, 0))
    def scan(piece, offset, q):
        assert type(piece) is tuple and piece
        sign, shift = 1, 0
        for i, item in enumerate(piece, offset):
            if q % 3 == 0:
                sign, shift = -sign, -shift
            shift += 3 * q + i + 1
            mode = read(item)
            if mode == 0:
                q = (q + 1) % 7 if q < 7 else q - 3
            elif mode == 1:
                q //= 2
            else:
                q = (q + 1) % states
        return q, Opaque((sign, shift))

    def join(a, b):
        s, m = read(a)
        t, n = read(b)
        return Opaque((s * t, t * m + n))

    def oracle(i, count, q):
        # Independent binary lifting on all possible inputs.
        step = [unpack(scan((items[i],), i, s)) for s in range(states)]
        x, y = 0, 1
        while count:
            if count & 1:
                q, (a, b) = step[q]
                x, y = a * x + b, a * y + b
            count >>= 1
            if count:
                double = []
                for t, (a, b) in step:
                    u, (c, d) = step[t]
                    double.append((u, (a * c, b * c + d)))
                step = double
        return q, (y - x, x)

    items = [Opaque(i) for i in range(3)]
    args = tuple(items), scan, join, zero
    engines = (base(*args, states=states), make(base, *args, states=states))
    checked = 0
    for i in (0, 1, 2, 0):
        for q in (18, 0, 6, 2, 15, 9, 1):
            for count in (1, 9, (1 << 63) - 1, 3, 10**12, 0, 7, 19, 32):
                want = oracle(i, count, q)
                for obj in engines:
                    assert unpack(obj.repeat(i, count, q)) == want
                checked += 1
        items[i] = Opaque(1)
        for obj in engines:
            assert obj.replace(((i, Opaque(2)), (i, items[i]))) is None
    return checked


def localized(base):
    # Several changed runs, clipping, adjacent slots straddling a block
    # boundary, repeated writes, partial queries and leaving the hot set.
    data = [Opaque(i) for i in range(101)]
    def scan(piece, offset, state):
        assert type(piece) is tuple and piece
        return 0, Opaque(tuple((j, read(x)) for j, x in enumerate(piece, offset)))

    def join(a, b):
        return Opaque(read(a) + read(b))

    args = tuple(data), scan, join, Opaque(())
    engines = base(*args, width=3), make(base, *args, width=3)
    for turn, selected in enumerate(((), (0, 2, 3, 50, 100), (3, 50, 0, 2, 100),
                                      (3,), (2, 100), (99,), (1, 30), (1, 30))):
        edits = tuple((i, Opaque(-turn-i)) for i in selected + selected[:1])
        for i, x in edits:
            data[i] = x
        for obj in engines:
            obj.replace(edits)
            expected = tuple((j, read(x)) for j, x in enumerate(data))
            assert unpack(obj.query(0, len(data))) == (0, expected)
            assert unpack(obj.query(2, 5)) == (0, expected[2:5])
            if turn in (4, 7):
                assert unpack(obj.query(1, 100)) == (0, expected[1:100])


def reuse(base):
    joins = 0
    def scan(piece, offset, state):
        return state, next((x for x in piece if x is not None), None)

    def join(a, b):
        nonlocal joins
        joins += 1
        return b if a is None else a

    data = tuple(Opaque(i) for i in range(73))
    obj = make(base, data, scan, join, None, width=4)
    assert obj.query(0, 73)[1] is data[0]
    joins = 0
    obj.replace(((4, Opaque(-1)),))
    assert obj.query(0, 73)[1] is data[0] and joins == 1
    obj.replace(((0, None), (1, None)))
    assert obj.query(0, 73)[1] is data[2]
    assert obj.query(0, 2)[1] is None


def cycle_counts(factory):
    reads = joins = 0
    def scan(piece, offset, state):
        nonlocal reads
        reads += len(piece)
        return (state + 1) % 31, state + 1

    def join(a, b):
        nonlocal joins
        joins += 1
        return a + b

    obj = factory((None,), scan, join, 0, states=31)
    count = 1 << 60
    turns, tail = divmod(count, 31)
    assert obj.repeat(0, count) == (tail, 496 * turns + tail * (tail + 1) // 2)
    return reads, joins


def costs(factory):
    counts = [0, 0, 0]
    def scan(piece, offset, state):
        counts[0] += len(piece)
        counts[1] += 1
        return state, sum(piece)

    def join(a, b):
        counts[2] += 1
        return a + b

    def run(stream):
        data = list(range(2048))
        obj = factory(tuple(data), scan, join, 0, width=32)
        result = []
        for edits in stream:
            counts[:] = [0, 0, 0]
            obj.replace(edits)
            for i, v in edits:
                data[i] = v
            assert obj.query(0, len(data)) == (0, sum(data))
            result.append(tuple(counts))
        return result

    sparse = run(((), ((1, 5000),), ((12, -3), (14, -5), (47, 4200)), ()))
    hot = run([()] + [((1008, 1008 + step),) for step in range(1, 9)])
    return sparse, tuple(map(sum, zip(*hot[:3]))), tuple(map(sum, zip(*hot[3:])))


def check(path):
    source = spec_from_file_location("reference_interval", path)
    module = module_from_spec(source)
    source.loader.exec_module(module)
    base = module.Interval
    checked = 0
    for n in (0, 1, 2, 5, 7, 8, 9, 11, 17, 36, 57, 130):
        for w in (1, 3, 8, 255):
            for states in (1, 5):
                checked += interleaved(base, n, w, states, 1 if states == 1 else 2)
    print("Checked", checked, "ordered results and", large_repeats(base), "large and small powers")
    localized(base)
    reuse(base)

    def fresh(*a, **kw):
        return make(base, *a, **kw)
    original, candidate = costs(base), costs(fresh)
    print("Per query (items scanned, scan calls, joins)")
    print("Interval ", original[0])
    print("Candidate", candidate[0])
    assert candidate[0] == [(2048, 64, 63), (32, 1, 6), (64, 2, 6), (0, 0, 0)]
    assert original[0][0] == (2048, 1, 0) and original[0][1][0] == 2048
    print("Same position through edit two and next six")
    print("Interval ", original[1:])
    print("Candidate", candidate[1:])
    assert candidate[2] == (6, 6, 12)
    turns = cycle_counts(base), cycle_counts(fresh)
    print("Cycle (items, joins) Interval and Candidate", turns)
    assert turns == ((31, 1736), (31, 126))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 -B check.py path/to/interval.py")
    check(sys.argv[1])

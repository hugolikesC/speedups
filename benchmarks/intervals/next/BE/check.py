"""Supply interval.py as the single argument. No benchmark data is required."""

import sys
from importlib.util import module_from_spec, spec_from_file_location
from random import Random

from candidate import make


class Opaque:
    __slots__ = ('value',)
    __hash__ = None

    def __init__(self, value):
        object.__setattr__(self, 'value', value)

    def _deny(self, *args):
        raise AssertionError('unexpected operation on opaque value')

    __setattr__ = __eq__ = __lt__ = __iter__ = __bool__ = __getitem__ = _deny


def compare(got, expected):
    assert type(got) is tuple and len(got) == 2
    assert type(got[0]) is int and type(got[1]) is Opaque
    assert got[0] == expected[0] and got[1].value == expected[1].value


def mixed(base, seed):
    rng = Random(seed)
    unit = Opaque(())

    def join(a, b):
        return Opaque(a.value + b.value)

    for n, w, states in ((0, 1, 1), (1, 16, 4), (13, 1, 2), (23, 3, 4),
                         (96, 16, 8), (110, 17, 9), (173, 7, 19), (291, 33, 3)):
        def scan(piece, start, q):
            assert type(piece) is tuple and piece
            log = []
            for i, x in enumerate(piece, start):
                log.append((i, q, x.value))
                q = (q * 3 + x.value + i) % states
            return q, Opaque(tuple(log))

        initial = tuple(Opaque(rng.randrange(20)) for _ in range(n))
        data = list(initial)
        original = base(initial, scan, join, unit, width=w, states=states)
        engine = make(base, initial, scan, join, unit, width=w, states=states)
        other = make(base, initial, scan, join, unit, width=w, states=states)
        saved = []
        for turn in range(120):
            if turn in (41, 93):
                assert engine.clear() is None and original.clear() is None
            if n and turn % 3 == 1:
                p = rng.randrange(n)
                batch = [(p, Opaque(-1))]
                for _ in range(n if turn % 31 == 1 else rng.randrange(1, 5)):
                    batch.append((rng.randrange(n), Opaque(rng.randrange(12))))
                batch.append((p, data[p] if turn % 2 else Opaque(30)))
                for index, value in batch:
                    data[index] = value
                edits = tuple(batch)
                assert original.replace(edits) is None and engine.replace(edits) is None
            assert engine.replace(()) is None
            q = turn % states
            left = rng.randrange(n + 1)
            right = rng.randrange(left, n + 1)
            for lo, hi in ((0, n), (left, right), (left, n), (0, right), (left, left)):
                truth = scan(tuple(data[lo:hi]), lo, q) if lo < hi else (q, unit)
                compare(original.query(lo, hi, q), truth)
                got = engine.query(lo, hi, q)
                compare(got, truth)
                compare(engine.query(lo, hi, q), truth)
                if turn % 29 == 0:
                    saved.append((got, truth))
            if n:
                i, count = rng.randrange(n), rng.randrange(20)
                state, info = q, ()
                for _ in range(count):
                    state, part = scan((data[i],), i, state)
                    info += part.value
                result = engine.repeat(i, count, q)
                compare(result, (state, Opaque(info)))
                compare(result, original.repeat(i, count, q))
                compare(other.query(0, n, q), scan(initial, 0, q))
        del engine, other, original
        for reply, expected in saved:
            compare(reply, expected)


def powers(base):
    # A transient leading into a three-state cycle. The output combines
    # a signed sum with ordered composition of noncommuting permutations.
    unit = Opaque((0, (0, 1, 2)))

    def join(left, right):
        x, a = left.value
        y, b = right.value
        return Opaque((x + y, tuple(b[i] for i in a)))

    def scan(piece, start, q):
        acc = unit
        for i, item in enumerate(piece, start):
            code = item.value + i + q
            op = (1, 0, 2) if code % 2 else (1, 2, 0)
            acc = join(acc, Opaque((code - 7, op)))
            q = (q + 1 if q < 6 else 4) if item.value else 0
        return q, acc

    data = tuple(Opaque(i) for i in range(12))
    old = base(data, scan, join, unit, width=2, states=7)
    new = make(base, data, scan, join, unit, width=2, states=7)
    counts = (0, 1, 2, 5, 9, 17, (1 << 63) - 1, 1 << 60, 11, 3)
    for batch in ((), ((4, Opaque(0)), (4, Opaque(41))), ((4, Opaque(0)),)):
        new.replace(batch)
        old.replace(batch)
        for i in (0, 4, 11):
            for q in range(7):
                for count in counts:
                    compare(new.repeat(i, count, q), old.repeat(i, count, q))
        compare(new.query(0, len(data)), old.query(0, len(data)))


def repairs(base, dense, candidate):
    # Counters observe the work but play no part in the calculation.
    scanned = joins = 0
    n = 4096
    unit = Opaque(0 if dense else n * 4)

    def scan(piece, offset, q):
        nonlocal scanned
        scanned += len(piece)
        best = unit
        total = 0
        for item in piece:
            total += item.value
            if item.value < best.value:
                best = item
        return (q + total) % 4, Opaque(total) if dense else best

    def join(a, b):
        nonlocal joins
        joins += 1
        if dense:
            return Opaque(a.value + b.value)
        return a if a.value <= b.value else b

    initial = tuple(Opaque(i + 1) for i in range(n))
    data = list(initial)
    args = initial, scan, join, unit
    engine = (make(base, *args, width=64, states=4) if candidate
              else base(*args, width=64, states=4))
    for turn in range(11):
        if turn:
            stride = 16 if dense else 512
            positions = range(1 + turn % 14, n, stride)
            edits = tuple((i, Opaque(i + 1 + 4 * turn)) for i in positions)
            engine.replace(edits)
            for i, value in edits:
                data[i] = value
        q, reply = engine.query(0, n, 1)
        total = sum(v.value for v in data)
        assert q == (1 + total) % 4
        assert reply.value == (total if dense else min(v.value for v in data))
    return scanned, joins


def orbit_work(base, candidate):
    scans = joins = 0

    def scan(piece, offset, q):
        nonlocal scans
        scans += 1
        assert len(piece) == 1 and offset == 0
        return (q + 1) % 31, Opaque(q)

    def join(a, b):
        nonlocal joins
        joins += 1
        return Opaque(a.value + b.value)

    args = (Opaque(0),), scan, join, Opaque(0)
    engine = make(base, *args, states=31) if candidate else base(*args, states=31)
    for count in ((1 << 63) - 1, 7, 0, (1 << 63) - 1):
        periods, rem = divmod(count, 31)
        compare(engine.repeat(0, count), (rem, Opaque(periods * 465 + sum(range(rem)))))
    return scans, joins


def retention(base):
    # Exact partial ranges must survive disjoint changes, and a later
    # overlapping change must still be visible. Exercise capacity boundaries.
    def scan(piece, offset, q):
        return q, sum(x.value + j for j, x in enumerate(piece, offset))

    def plus(a, b):
        return a + b

    data = [Opaque(i) for i in range(312)]
    engine = make(base, tuple(data), scan, plus, 0, width=17, states=13)
    for i in range(len(data)):
        count = i + 1
        q = i % 13
        assert engine.repeat(i, count, q) == (q, 2 * i * count)
        assert engine.query(i, i + 1, q) == (q, 2 * i)
    for q in range(13):
        for count in range(2, 70):
            assert engine.repeat(1, count, q) == (q, 2 * count)
    for edits in ((), ((0, Opaque(-10)),), ((18, Opaque(-94)),),
                  tuple((i, Opaque(2 * i)) for i in range(312))):
        engine.replace(edits)
        for i, value in edits:
            data[i] = value
        for lo, hi in ((11, 65), (11, 65), (0, 312), (41, 312), (0, 311)):
            assert engine.query(lo, hi) == scan(data[lo:hi], lo, 0)
        assert engine.repeat(1, 20) == (0, (data[1].value + 1) * 20)


def main(path):
    spec = spec_from_file_location('interval_reference', path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    base = module.Interval
    for seed in (1, 2):
        mixed(base, seed)
    powers(base)
    retention(base)
    for dense in (False, True):
        a = repairs(base, dense, False)
        b = repairs(base, dense, True)
        print('dense' if dense else 'scattered', 'scanned and joins', 'base', a, 'candidate', b)
    print('cycle scans and joins', 'base', orbit_work(base, False),
          'candidate', orbit_work(base, True))
    print('All interval checks passed.')


if __name__ == '__main__':
    main(sys.argv[1])

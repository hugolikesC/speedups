"""Deterministic checks for _frontier. All timing is outside this script."""

import argparse
from collections import Counter
from itertools import product
from operator import itemgetter
from pathlib import Path
import random
import sys
import weakref


def verify(rank, rows, limit):
    expected = tuple(sorted(rows, key=itemgetter(0, 1))[:limit])
    counts = Counter(row[0] for row in rows)
    selected = {row[0] for row in expected}
    need = Counter(id(r) for r in rows if r[0] in selected and counts[r[0]] > 1)
    first = list(map(id, rows)) if len(rows) > 1 and expected else []
    calls = 0
    for field_a, field_b in product((False, True), repeat=2):
        seen, touched = [], []

        def primary(row):
            seen.append(id(row))
            return row[0]

        def secondary(row):
            touched.append(id(row))
            return row[1]

        got = rank(rows, 0 if field_a else primary, 1 if field_b else secondary, limit)
        assert type(got) is tuple and len(got) == len(expected)
        assert all(x is y for x, y in zip(got, expected))
        assert seen == ([] if field_a else first)
        assert Counter(touched) == (Counter() if field_b else need)
        calls += 1
    return calls


def examples(rank):
    # An evicted row can still win the last place by its second key. When
    # tied on both keys, an evicted row can precede an earlier overflow entry.
    first = (4, 9, [])
    second = (4, 1, [])
    other = (4, 1, [])
    rows = (first, second, other, (2, 1, []), (7, 0, []), first, other, second)
    assert rank(rows=rows, primary=0, secondary=1, limit=2)[1] is second
    for limit in (None, 0, 1, 2, 3, 4, len(rows), 10**100):
        verify(rank, rows, limit)
    assert rank(rows, 1, 0) == tuple(sorted(rows, key=itemgetter(1, 0)))
    assert rank(rows, 0, 0, 2)[1] is first
    higher = tuple(("other", i % 5, i // 3) for i in range(150))
    assert rank(higher, 1, 2) == tuple(sorted(higher, key=itemgetter(1, 2)))
    # Many ties are retained, then a lower cutoff makes them irrelevant.
    falling = tuple((p, j % 4) for p in range(12, 0, -1) for j in range(33))
    for k in (1, 16, 64, 97):
        verify(rank, falling, k)
    # Oversized integers discovered after filling the heap and during refinement.
    for sign in (-1, 1):
        large = 2**310 * sign
        inputs = tuple((3 if i != 65 else large, i if i != 80 else large)
                       for i in range(257))
        for k in (1, 16, 64, None):
            verify(rank, inputs, k)
    # Pure callables still support unhashable, unordered records.
    objects = tuple({"field": i % 7, "seq": -i} for i in range(200))
    assert rank(objects, itemgetter("field"), itemgetter("seq"), 16) == tuple(
        sorted(objects, key=itemgetter("field", "seq"))[:16]
    )


def differential(rank):
    rng = random.Random(951337)
    keys = [
        [0],
        [0, 1, 2],
        [1, 2, 3, -(2**63), 2**63 - 1, -1, 255, 256],
        [0, 1, -1, 2**91, -(2**201), 10**100],
        ["", "a", "a\x00", "A", "👒", "\ud800", "\uffff", "α", "世界", "e\u0301"],
        [b"\x00", b"", b"a", b"a\x00", b"\xff", b"\xff\x00"],
    ]
    calls = 0
    for n in (0, 1, 2, 3, 4, 7, 8, 15, 16, 17, 63, 64, 65, 127, 128, 129, 255, 256, 257, 513):
        for i, pool in enumerate(keys):
            later = keys[(i + n) % len(keys)]
            rows = tuple((rng.choice(pool), rng.choice(later), []) for _ in range(n))
            for k in (0, 1, 2, 16, 64, n // 4, n // 4 + 1, n - 1 if n else 0, None):
                calls += verify(rank, rows, k)
    return calls


def expect(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError("expected " + kind.__name__)


def invalid(rank):
    class SubTuple(tuple):
        pass

    class SubInt(int):
        pass

    rows = ((2, "b"), (2, "a"), (3, "c"))
    for bad in ([], SubTuple(rows), iter(rows)):
        expect(TypeError, rank, bad, 0, 1)
    for bad in (None, True, False, SubInt(0), 1.0, "field", object()):
        expect(TypeError, rank, rows, bad, 0, 0)
        expect(TypeError, rank, rows, 0, bad)
        if bad is not None:
            expect(TypeError, rank, rows, 0, 1, bad)
    for negative in (-1, -(10**140)):
        expect(ValueError, rank, rows, negative, 0)
        expect(ValueError, rank, rows, 0, negative, 0)
        expect(ValueError, rank, rows, 0, 1, negative)
    for missing in (2, 10**140):
        expect(IndexError, rank, rows, missing, 0)
        expect(IndexError, rank, rows, 0, missing, 1)
        assert rank(((1,), (2,)), 0, missing, 1) == ((1,),)
    for badrow in ([2, "z"], SubTuple(rows[0]), None):
        expect(TypeError, rank, rows + (badrow,), 0, 1, 1)
        expect(TypeError, rank, rows + (badrow,), lambda x: 0, 1, 1)
    for bad in (None, True, SubInt(2), 1.5, []):
        expect(TypeError, rank, ((1, 0), (1, bad)), 0, 1)
        expect(TypeError, rank, ((1, 0), (bad, 1)), 0, 1)
    expect(TypeError, rank, rows + ((2, b"a"),), 0, 1)
    expect(TypeError, rank, ((1, "ab"), (1, "y"), (2, 1), (2, 2)), 0, 1)
    expect(TypeError, rank, rows, 0, 1, flags=1)
    expect(TypeError, rank, rows, 0, 1, 5, limit=1)
    assert rank((), 0, 1) == ()
    assert rank(((),), 10, 20) == ((),)


def lifetime(rank):
    class Failed(Exception):
        pass

    class Key:
        def __init__(self, idx, fault):
            self.idx, self.fault, self.calls = idx, fault, 0

        def __call__(self, row):
            self.calls += 1
            if self.calls == self.fault:
                raise Failed(self.fault)
            return row[self.idx]

    rows = tuple(("unique text " * 10, 2**130 + i) for i in range(80))
    def counts():
        return tuple(sys.getrefcount(x) for r in rows for x in (r, r[0], r[1]))

    initial = counts()
    for fault in (1, 8, 12, 79, 80, None):
        for first, second in ((Key(0, fault), 1), (0, Key(1, fault))):
            callback = first if isinstance(first, Key) else second
            before = sys.getrefcount(callback)
            if fault is None:
                assert rank(rows, first, second, 8) == rows[:8]
            else:
                expect(Failed, rank, rows, first, second, 8)
            assert initial == counts()
            assert before == sys.getrefcount(callback)
    callback = Key(1, None)
    ref = weakref.ref(callback)
    assert rank(rows, 0, callback, 1) == (rows[0],)
    del callback
    assert ref() is None

    def nested(row):
        assert rank(rows, 0, 1, 8) == rows[:8]
        return row[0]

    assert rank(rows, nested, 1, 8) == rows[:8]
    assert initial == counts()


def main():
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    directory = parser.parse_args().out.resolve()
    sys.path.insert(0, str(directory))
    import _frontier
    assert Path(_frontier.__file__).resolve().parent == directory
    rank = _frontier.rank
    examples(rank)
    invalid(rank)
    lifetime(rank)
    print("Verified projection modes, ties, faults, reentry and release")
    print("Differential cases", differential(rank))


if __name__ == "__main__":
    main()

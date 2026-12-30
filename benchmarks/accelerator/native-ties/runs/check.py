"""Untimed differential and lifetime checks for the local _rankruns extension."""

from collections import Counter
from itertools import product
from operator import itemgetter
from pathlib import Path
import random
import sys
import weakref

if not __debug__:
    raise RuntimeError("Run checks without optimization flags")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import _rankruns

assert Path(_rankruns.__file__).resolve().parent == Path(__file__).resolve().parent
rank = _rankruns.rank
first, second = itemgetter(0), itemgetter(1)


class Trap(list):
    def __eq__(self, other):
        raise AssertionError("compared two payloads")

    def __lt__(self, other):
        raise AssertionError("ordered two payloads")


def check(rows, limit):
    expected = tuple(sorted(rows, key=lambda row: (row[0], row[1]))[:limit])
    seen, extra = [], []

    def primary(row):
        seen.append(id(row))
        return row[0]

    def secondary(row):
        extra.append(id(row))
        return row[1]

    result = rank(rows, primary, secondary, limit)
    assert type(result) is tuple
    assert len(result) == len(expected)
    assert all(x is y for x, y in zip(expected, result))
    assert seen == ([id(r) for r in rows] if result and len(rows) > 1 else [])
    selected = {r[0] for r in expected}
    groups = Counter(first(r) for r in rows)
    needed = [id(r) for r in rows if first(r) in selected and groups[first(r)] > 1]
    assert Counter(extra) == Counter(needed)


def fixed():
    x = Trap([1, "b"])
    y = Trap([1, "b"])
    rows = (x, y, x, Trap([2, "a"]), Trap([1, "a"]), Trap([-2, "y"]))
    for limit in (None, 0, 1, 2, 3, 4, 5, 6, 7, 10**1000):
        check(rows, limit)
        check((x,), limit)
        check((), limit)
    assert rank(rows=rows, secondary=second, limit=3, primary=first)[-1] is x
    assert rank(rows, first, secondary=second)[3] is y
    assert rank(rows, first, second)[4] is x
    assert rank(rows, first, second, 5)[3] is y
    # The minimum arrives after several ties, and the tie extends over the cutoff.
    tied = tuple(Trap([9 if i < 67 else 2, -i]) for i in range(140))
    for limit in (1, 2, 64, 74, 128, 139):
        check(tied, limit)
    # Equal values with distinct identities must keep their original order.
    values = tuple([1, 7] for _ in range(307))
    check(values, 75)
    check(values, None)
    # Oversized integer conversions both early and late, including in later runs.
    for sign in (-1, 1):
        for offset in (0, 1, 7, 47, 199):
            values = [Trap([i % 5, -i]) for i in range(200)]
            values[offset][1] = sign << 600
            check(tuple(values), None)
            values[offset][0] = sign << 500
            check(tuple(values), None)
    # Skip every primary and secondary callback where nothing can be reordered.
    def forbidden(row):
        raise AssertionError("unexpected key call")
    assert rank(rows, forbidden, forbidden, 0) == ()
    assert rank((x,), forbidden, forbidden) == (x,)
    assert rank((x, rows[-1]), first, forbidden)[0] is rows[-1]
    assert rank(rows, first, forbidden, 1)[0] is rows[-1]


def exhaustive():
    cases = 0
    for n in range(6):
        for codes in product(range(4), repeat=n):
            rows = tuple(Trap([c // 2, c % 2]) for c in codes)
            for limit in range(n + 2):
                check(rows, limit)
                cases += 1
    return cases


def generated():
    rng = random.Random(359173)
    cases = 0
    integers = [0, -1, 1, -2**63, 2**63 - 1, -(2**63) + 1, -256, 255, 256, 2**32]
    strings = ["", "a", "a\0", "\0x", "é", "e\u0301", "中文", "\ud801", "🍇", "\U0010ffff"]
    blobs = [b"", b"\0", b"x\0", b"\xff", b"xx", b"\x80", b"\x80x", b"a" * 175]
    choices = [
        lambda i: rng.choice(integers),
        lambda i: rng.randrange(-(2**63), 2**63),
        lambda i: rng.randrange(8) << 37,
        lambda i: rng.choice(strings),
        lambda i: rng.choice(blobs),
        lambda i: rng.randrange(-10, 11) << 200,
        lambda i: str(rng.randrange(1000)),
        lambda i: rng.randrange(1000).to_bytes(3, "little"),
        lambda i: i // 2,
        lambda i: 1,
        lambda i: -i,
        lambda i: i * 2**32 + 1,
    ]
    for n in (2, 3, 15, 16, 17, 31, 33, 64, 127, 128, 129, 255, 331, 1013):
        for j, make in enumerate(choices):
            for delta in (0, 1, 2, 4, 7):
                make_other = choices[(j + delta) % len(choices)]
                rows = tuple(Trap([make(i), make_other(i)]) for i in range(n))
                for k in (0, 1, 2, 13, n // 2, n - 1, n, 10**100, None):
                    check(rows, k)
                    cases += 1
    for j in (0, 1, 3, 4, 5, 9):
        rows = tuple(Trap([choices[j](i), choices[1](i)]) for i in range(16391))
        for k in (1, 2, 70, 8349, None):
            check(rows, k)
            cases += 1
    return cases


def expect(kind, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except kind:
        return
    raise AssertionError("expected exception " + kind.__name__)


def invalid():
    class TupleSubclass(tuple):
        pass

    class IntSubclass(int):
        pass

    rows = ((0, 2), (0, 1), (1, 1), (1, 2))
    for bad in (None, 0, [], list(rows), TupleSubclass(rows), iter(rows)):
        expect(TypeError, rank, bad, first, second)
    for n in (True, False, 0.0, b"1", IntSubclass(1), [0]):
        expect(TypeError, rank, rows, first, second, n)
    for n in (-1, -sys.maxsize, -(10**500)):
        expect(ValueError, rank, rows, first, second, n)
    for bad in (0, False, "oops", None, object()):
        expect(TypeError, rank, (), bad, second)
        expect(TypeError, rank, rows, first, bad, 0)
    for value in (None, 3.1, object(), IntSubclass(2), False, (), []):
        expect(TypeError, rank, rows, lambda r: value, second)
        expect(TypeError, rank, rows, first, lambda r: value)
    expect(TypeError, rank, rows, lambda r: b"" if r[0] else "", second)
    expect(TypeError, rank, rows, first, lambda r: 4 if r[0] else b"4")
    expect(TypeError, rank, rows, first)
    expect(TypeError, rank, rows, first, second, 2, 1)
    expect(TypeError, rank, rows, first, second, unknown=0)
    expect(TypeError, rank, rows, first, second, 1, limit=1)
    check(rows, 3)


def lifetime():
    class Failure(Exception):
        pass

    class Callback:
        def __init__(self, index, error_at=-1):
            self.index, self.error_at, self.count = index, error_at, 0

        def __call__(self, row):
            self.count += 1
            if self.count == self.error_at:
                raise Failure((self.index, self.error_at))
            return row[self.index]

    rows = tuple(Trap([str(i // 5) * 105, 2**180 + i]) for i in range(40))
    expected = tuple(sys.getrefcount(x) for r in rows for x in (r, r[0], r[1]))
    for i in (0, 1):
        for j in range(1, len(rows) + 1):
            funcs = (Callback(0, j if i == 0 else -1), Callback(1, j if i == 1 else -1))
            refs = tuple(weakref.ref(fn) for fn in funcs)
            before = tuple(sys.getrefcount(fn) for fn in funcs)
            try:
                rank(rows, *funcs)
            except Failure as error:
                assert error.args == ((i, j),)
            else:
                raise AssertionError("callback error was lost")
            assert tuple(sys.getrefcount(fn) for fn in funcs) == before
            del funcs
            assert all(ref() is None for ref in refs)
            assert expected == tuple(sys.getrefcount(x) for r in rows for x in (r, r[0], r[1]))
    funcs = (Callback(0), Callback(1))
    refs = tuple(weakref.ref(fn) for fn in funcs)
    for _ in range(25):
        result = rank(rows, *funcs, 7)
        del result
    del funcs
    assert all(ref() is None for ref in refs)
    assert expected == tuple(sys.getrefcount(x) for r in rows for x in (r, r[0], r[1]))
    check(rows, None)


def nested():
    rows = ((1, 2), (1, 1), (0, 4))

    def inside(row):
        assert rank(rows, first, second, 2) == ((0, 4), (1, 1))
        return row[0]

    assert rank(rows, inside, second) == ((0, 4), (1, 1), (1, 2))
    assert rank(rows, first, inside) == ((0, 4), (1, 2), (1, 1))

    def recursive(row):
        rank(rows, recursive, second)

    old = sys.getrecursionlimit()
    try:
        sys.setrecursionlimit(80)
        expect(RecursionError, rank, rows, recursive, second)
    finally:
        sys.setrecursionlimit(old)
    check(rows, 1)


if __name__ == "__main__":
    fixed()
    invalid()
    lifetime()
    nested()
    print("Verified identity, exact callback budgets, errors, release and reentry")
    print("Exhaustive cases", exhaustive())
    print("Generated cases", generated())

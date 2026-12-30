"""Deterministic checks for the local _rankbuckets build. No timing."""
import gc
import itertools
from operator import itemgetter
from pathlib import Path
import random
import sys
import weakref

if not __debug__:
    raise SystemExit("Assertions are required")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from _rankbuckets import rank


class Opaque(list):
    def __eq__(self, other):
        raise AssertionError("row equality")

    def __lt__(self, other):
        raise AssertionError("row ordering")


def reject(error, *args, **kwargs):
    try:
        rank(*args, **kwargs)
    except error:
        return
    raise AssertionError(error)


def verify(rows, limit):
    expected = sorted(rows, key=lambda r: (r[0], r[1]))[:limit]
    seen = [[], []]

    def first(r):
        seen[0].append(id(r))
        return r[0]

    def second(r):
        seen[1].append(id(r))
        return r[1]

    result = rank(rows, primary=first, secondary=second, limit=limit)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(x is y for x, y in zip(result, expected))
    eligible = rows if expected and len(rows) > 1 else ()
    assert seen[0] == list(map(id, eligible))
    counts = {}
    for row in rows:
        counts[row[0]] = counts.get(row[0], 0) + 1
    selected = {row[0] for row in expected}
    required = [id(r) for r in rows if counts[r[0]] > 1 and r[0] in selected]
    assert sorted(seen[1]) == sorted(required)
    return 1


def cases():
    total = 0
    for n in range(5):
        for pairs in itertools.product(tuple(itertools.product(range(3), range(2))), repeat=n):
            rows = tuple(Opaque(ab) for ab in pairs)
            for k in range(n + 1):
                total += verify(rows, k)
    rng = random.Random(605309)
    fields = (int, lambda x: x * (1 << 257) - 5,
              lambda x: "\udc00🦎\0" + str(x), lambda x: b"\0\xff" + str(x).encode())
    for n in (0, 1, 2, 7, 12, 13, 16, 23, 32, 63, 64, 65, 97, 511, 512, 513):
        for width in (1, 3, n + 1):
            a, b = rng.choice(fields), rng.choice(fields)
            rows = tuple(Opaque((a(rng.randrange(width)), b(rng.randrange(-8, 9))))
                         for i in range(n))
            for k in (None, 0, 1, 2, n // 8, n // 8 + 1, 63, 64, 65, n, n + 1, 10**100):
                total += verify(rows, k)
    same = [5, 2]
    rows = ([5, 2], same, [0, 6], [5, 2], same, [0, 3], [5, 1], same) * 20
    for k in range(len(rows) + 1):
        total += verify(rows, k)
    # Equal integer hashes force the bounded-probe fallback. Earlier chains
    # reconnect with later occurrences, including at a truncated boundary.
    for direction in (1, -1):
        rows = tuple(Opaque((direction * (x % 77) * sys.hash_info.modulus, x % 5))
                     for x in [*range(25), *range(246), *range(25)])
        for k in (1, 2, 32, 64, 65, 101, 250, len(rows) - 1, None):
            total += verify(rows, k)
    for a, b in itertools.product(fields, repeat=2):
        rows = tuple(Opaque((a((i * 7) % 13), b((i * 53) % 11))) for i in range(601))
        for k in (0, 1, 8, 32, 64, 65, 300, None):
            total += verify(rows, k)
    # Already ordered, descending, all tied and a single late oversized int.
    for sequence in (list(range(1160)), list(range(1201))[::-1], [2] * 1131,
                     [*range(420), -(1 << 600), 1 << 600]):
        for rows in (tuple(Opaque((x, 1)) for x in sequence),
                     tuple(Opaque((1, x)) for x in sequence)):
            for k in (1, 2, 17, 64, 65, 200, 800, None):
                total += verify(rows, k)
    return total


def invalid():
    class Tuple(tuple):
        pass

    class Int(int):
        pass

    reject(TypeError)
    reject(TypeError, (), int, int, None, False)
    reject(TypeError, (), int, int, unknown=True)
    reject(TypeError, (), int, int, 1, limit=1)
    for t in (Tuple(), [], 4):
        reject(TypeError, t, int, int)
    for bad in (True, False, 0.0, "1", Int(1)):
        reject(TypeError, (), int, int, bad)
    for k in (-1, -(10**100)):
        reject(ValueError, (), int, int, k)
    reject(TypeError, (), 0, int, 0)
    reject(TypeError, (1,), int, None)
    for invalid_key in (lambda _: [], lambda _: 1.2, lambda _: Int(3), lambda _: True,
                        lambda r: 1 if r else b"abc"):
        reject(TypeError, (1, 0) * 50, invalid_key, int)
        reject(TypeError, (1, 0) * 50, lambda _: 1, invalid_key)
    def forbidden(_):
        raise AssertionError("unneeded callback")
    assert rank((0,), forbidden, forbidden) == (0,)
    assert rank((2, 1), forbidden, forbidden, 0) == ()
    assert rank((2, 0, 2), int, forbidden, 1) == (0,)
    assert rank(rows=(2, 1), primary=int, secondary=forbidden) == (1, 2)


def lifetimes():
    rows = tuple(Opaque((int(str(1000 + i % 23)), str(i + 1000))) for i in range(700))
    first, second = itemgetter(0), itemgetter(1)
    refs = [*rows, *(x for r in rows for x in r), first, second, rows]
    counts = lambda: [sys.getrefcount(x) for x in refs]
    def exercise():
        for k in (1, 2, 60, 275, None):
            for failure in (1, 3, 17, 30):
                for which in (0, 1):
                    token = RuntimeError("sentinel")
                    count = 0
                    def stop(r):
                        nonlocal count
                        count += 1
                        if count == failure:
                            raise token
                        return r[which]
                    callbacks = (first, stop) if which else (stop, second)
                    try:
                        rank(rows, *callbacks, k)
                    except RuntimeError as exc:
                        assert exc is token
                        exc.__traceback__ = None
                    else:
                        raise AssertionError("exception missing")
                    assert count == failure
            assert len(rank(rows, first, second, k)) == (k or len(rows))
    exercise()
    gc.collect()
    before = counts()
    exercise()
    assert before == counts()
    gc.collect()
    assert before == counts()
    def object_refs():
        sample = tuple(Opaque((k % 7, k)) for k in range(151))
        def key(r):
            return r[0]
        result = rank(sample, key, second, 7)
        return [weakref.ref(obj) for obj in (*sample, key)]
    assert all(r() is None for r in object_refs())


def reentrant():
    def nested(i):
        assert rank((5, 3, 3, 0), int, int) == (0, 3, 3, 5)
        return i % 7
    rows = tuple(range(412, -1, -1))
    assert rank(rows, nested, nested) == tuple(sorted(rows, key=lambda x: x % 7))
    previous = sys.getrecursionlimit()
    def recursive(_):
        return rank((1, 2), recursive, int)
    try:
        sys.setrecursionlimit(80)
        reject(RecursionError, (1, 2), recursive, int)
    finally:
        sys.setrecursionlimit(previous)
    assert rank((3, 1, 1, 2), int, int) == (1, 1, 2, 3)


if __name__ == "__main__":
    n = cases()
    invalid()
    lifetimes()
    reentrant()
    print(sys.version.split()[0], n, "orders and work counts plus exceptions, lifetime and reentry passed")

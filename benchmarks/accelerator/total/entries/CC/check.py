"""Exact output checks and per-argument callback budgets."""

from collections import Counter
from candidate import run


class _Opaque:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("tested an output for truth")

    def __eq__(self, other):
        raise AssertionError("compared output objects")


def _check(items, prepare, finish):
    inputs = Counter(items)
    groups = Counter(map(prepare, items))
    calls = Counter()
    finishes = Counter()

    def first(x):
        calls[x] += 1
        assert calls[x] <= inputs[x]
        return prepare(x)

    def last(y):
        finishes[y] += 1
        assert finishes[y] <= groups[y]
        return finish(y)

    result = run(first, last, items)
    assert type(result) is tuple and len(result) == len(items)
    for x, r in zip(items, result):
        expected = finish(prepare(x))
        assert type(r) is type(expected) and r == expected
    return sum(calls.values()), sum(finishes.values())


def _identity(x):
    return x


def _false(x):
    return (None, False, (), 0, b"", "")[x % 6]


def _hand():
    # A display labels each bin with its aisle.
    records = ("c-01", "a-04", "c-09", "c-01")
    assert run(lambda s: s[:1], str.upper, records) == ("C", "A", "C", "C")
    assert _check((), _identity, _identity) == (0, 0)
    _check((b"42",), int, _false)
    _check((-1, -2, 0, 1 << 180) * 50, _identity, _false)
    _check((b"x",) * 4097, bytes.decode, lambda x: (x, 0, False))
    _check(("42", "18", "39") * 137, str.encode, bytes.upper)
    _check(tuple(range(513)), lambda x: x % 6, _false)
    assert run(_identity, _false, (0,) * 131072) == (None,) * 131072
    opaque = _Opaque()
    results = run(lambda x: x % 4, lambda _: opaque, tuple(range(4100)))
    assert len(results) == 4100 and all(type(v) is _Opaque for v in results)


def _traffic():
    for n in (15, 16, 31, 32, 4095, 4096, 4097, 8193):
        assert _check(tuple(range(n)), str, int) == (n, n)

    unique = tuple(range(4096))
    dense = tuple(range(64)) * 64
    assert _check(unique * 3, str, int) == (4096, 4096)
    repeated_tiles = tuple(range(12288))
    assert _check(repeated_tiles, lambda x: x % 4096, str) == (12288, 4096)
    # Fresh keys, a repeating block, then one new key between two hits.
    partial = dense[:2011] + (9001,) + dense[2012:]
    _check(unique + dense + partial + unique[::-1], lambda x: x // 5, _false)
    _check(partial + dense + unique, str, lambda s: s.encode() * 20)
    assert _check(dense, lambda x: x % 8, _false) == (64, 8)

    # Distinct inputs, shared intermediate values and large immutable outputs.
    numbers = tuple(range(12289))

    def project(x):
        return 23 if x == 6001 else x % 16

    def render(y):
        return bytes((y % 256,)) * 512

    assert _check(numbers, project, render) == (len(numbers), 17)
    assert _check(numbers, project, render) == (len(numbers), 17)

    # A single stride of 32 across the whole block would miss these repeats.
    def stripes(x):
        return x if x < 32 or x >= 4064 or x % 32 == 0 else 0

    assert _check(unique, stripes, render)[1] < len(unique)

    # All sampled positions can still be new when only the first half repeats.
    def hidden(x):
        return x if x < 32 or x >= 2048 or x % 32 == 0 else -1

    assert len(set(map(hidden, unique))) == 2144
    assert _check(unique, hidden, render) == (4096, 4096)


if __name__ == "__main__":
    _hand()
    _traffic()

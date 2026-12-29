"""Value, order and per-argument call checks for a two-stage map."""

from collections import Counter

from candidate import run


def _check(prepare, finish, items):
    first = Counter()
    second = Counter()

    def observed_prepare(x):
        first[x] += 1
        return prepare(x)

    def observed_finish(x):
        second[x] += 1
        return finish(x)

    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    actual = run(observed_prepare, observed_finish, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert not (first - Counter(items))
    assert not (second - Counter(prepared))
    return first, second


def main():
    assert run(str.upper, len, ("tea", "WATER", "Tea", "")) == (3, 5, 3, 0)
    _check(str, len, ())
    _check(str, len, (-37,))
    _check(bytes.upper, len, (b"tall",) * 5)
    _check(str.upper, str.lower, ("blue",) * 133)
    for n in (2, 35, 36, 37, 48, 63, 64, 65, 257, 1001):
        unique = tuple(range(n))
        _check(str, str.encode, unique)
        _check(lambda x: x % 5, str, unique)
        _check(lambda x: x // 4, lambda x: (x, False), unique[::-1])
        _check(lambda x: b"shared", lambda x: None, unique)

    # Both samples can miss isolated keys. A retry must keep the first results.
    sparse = tuple(1 if i == 173 else 2 if i == 397 else 0 for i in range(400))
    false_values = (False, 0, ())
    first, _ = _check(int, false_values.__getitem__, sparse)
    assert first == Counter({0: 1, 1: 1, 2: 1})
    _, second = _check(sparse.__getitem__, false_values.__getitem__, tuple(range(400)))
    assert second == Counter({0: 1, 1: 1, 2: 1})
    almost = (0, 0) + tuple(range(2, 400))
    _check(int, str, almost)
    _check(almost.__getitem__, str, tuple(range(400)))
    _check(lambda i: 0 if 20 <= i < 380 else i, str, tuple(range(400)))

    # A small apparent input vocabulary can hide enough new inputs to group
    # their intermediate values independently on the second attempt.
    rows = tuple("common" if i % 32 < 2 else str(i) for i in range(1024))
    _check(len, lambda n: (n, n * n), rows)
    _check(str.encode, bytes.upper, rows)
    blended = tuple(str(i if i % 7 == 0 else i % 11).encode("ascii")
                    for i in range(703))
    _check(bytes.decode, lambda s: frozenset(s), blended)
    _check(lambda x: x[-1:], bytes.hex, blended)
    _check(int, lambda n: -n, blended)
    _check(lambda x: x, lambda x: None, (-1, -2, 1 << 180, -1) * 113)

    # Exercise the maximum projection width with two distinct values.
    boundary = ("left", "right") * 65536
    assert run(str.upper, len, boundary) == (4, 5) * 65536
    assert run(len, lambda x: -x, boundary) == (-4, -5) * 65536


if __name__ == "__main__":
    main()

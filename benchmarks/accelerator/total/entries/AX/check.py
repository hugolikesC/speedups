"""Check equivalence, including callbacks permitted by each input occurrence."""

from collections import Counter

from candidate import run


class _Opaque:
    __slots__ = ()

    def _deny(self, *args):
        raise AssertionError("a final answer was treated as a key or flag")

    __eq__ = __hash__ = __bool__ = _deny


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for x, y in zip(actual, expected):
            _same(x, y)
    else:
        assert actual == expected


def _check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_budget = Counter(items)
    final_budget = Counter(prepared)

    def first(key):
        assert raw_budget[key] > 0
        raw_budget[key] -= 1
        return prepare(key)

    def second(key):
        assert final_budget[key] > 0
        final_budget[key] -= 1
        return finish(key)

    _same(run(first, second, items), expected)


def _same_key(x):
    return x


def main():
    _same(run(str, len, ()), ())
    _same(run(str, len, (-12,)), (3,))
    _same(run(lambda s: s[0], str.upper, ("red", "blue", "rose")), ("R", "B", "R"))

    answers = (None, False, (), 0, "", b"", (False, None), frozenset((3, 5)))
    for n in (1, 2, 7, 8, 9, 15, 16, 17, 63, 64, 65, 511, 512, 1024):
        unique = tuple(range(n))
        _check(unique, str, lambda s: (s, len(s)))
        _check(unique, lambda x: x % 8, answers.__getitem__)
        _check((b"a",) * n, bytes.upper, lambda key: ())
        _check(tuple(i % 11 for i in unique), lambda i: bytes([i % 5]), bytes.hex)
        _check(tuple(f"bay {i % 7}" for i in unique), str.encode, len)
    _check(tuple(range(2048)), lambda x: "one", lambda s: None)

    # Rare unsampled keys near the end at each stage require repair.
    items = tuple(11 if i == 239 else i % 2 for i in range(256))
    _check(items, str, str.upper)
    _check(tuple(range(256)), items.__getitem__, lambda x: x - 1)
    almost_constant = (b"z",) * 239 + (b"x",) + (b"z",) * 16
    _check(almost_constant, bytes.decode, str.upper)
    nested = tuple(37 if i == 4031 else i % 16 for i in range(4096))
    _check(nested, lambda i: 3 if i == 11 else i % 2, answers.__getitem__)
    hidden = tuple(i % 2 if i % 32 == 0 or i >= 992 else i for i in range(1024))
    _check(hidden, lambda i: i % 8, answers.__getitem__)
    opaque = _Opaque()
    result = run(str, lambda key: opaque, items)
    assert len(result) == len(items) and all(type(v) is _Opaque for v in result)

    sparse = tuple(range(301)) + (300,)
    _check(sparse, _same_key, abs)
    _check((0,) * 137 + tuple(range(300)) + (1, 2, 3) * 200, str, str.encode)
    _check((-1, -2, 1 << 180, -(1 << 180)) * 90, _same_key, lambda x: -x)
    _check((b"b", b"a", b"b", b"z") * 57, bytes.decode, str.upper)

    # Largest legal positional gather, with false-valued results.
    keys = ("r", "s", "t", "u") * 32768
    result = run(ord, lambda x: answers[x - ord("r")], keys)
    _same(result, (None, False, (), 0) * 32768)


if __name__ == "__main__":
    main()

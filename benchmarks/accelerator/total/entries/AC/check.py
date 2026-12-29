"""Value, type and per-key call checks for two-stage mapping."""

from collections import Counter
from candidate import run


class _Record(tuple):
    __slots__ = ()
    __hash__ = None


def _equal(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _equal(a, b)
    else:
        assert actual == expected


def _check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    inputs = Counter(items)
    middles = Counter(prepared)
    available = Counter()
    calls = [0, 0]

    def first(x):
        assert inputs[x] > 0
        inputs[x] -= 1
        key = prepare(x)
        available[key] += 1
        calls[0] += 1
        return key

    def second(key):
        assert 0 < available[key] <= middles[key]
        available[key] -= 1
        middles[key] -= 1
        calls[1] += 1
        return finish(key)

    _equal(run(first, second, items), expected)
    return tuple(calls)


def _falsey(x):
    return (False, 0, (), None, (None, False))[x % 5]


def main():
    band = lambda x: x // 10
    tiny = (10, 10, 11, 20, 12, 20, 13)
    _equal(run(band, _falsey, tiny), (0, 0, 0, (), 0, (), 0))
    assert _check(tiny, band, _falsey) == (6, 2)
    assert _check((), band, _falsey) == (0, 0)
    assert _check((30,), band, _falsey) == (1, 1)
    assert _check((3, 3), band, _falsey) == (1, 1)
    assert _check((3, 4), band, _falsey) == (2, 1)
    assert _check((3, 14), band, _falsey) == (2, 2)
    assert _check((0, 1, 2) * 5, lambda x: x, _falsey) == (15, 15)
    assert _check((3,) * 1025, band, _falsey) == (1, 1)
    assert _check(tuple(range(256)), lambda x: b"single", len) == (256, 1)
    assert _check(tuple(range(256)), lambda x: x % 4, _falsey) == (256, 4)

    large = 2**241 + 77
    for n in (15, 16, 17, 63, 64, 65, 127, 128, 129, 547, 8192):
        _check(tuple(range(n)), lambda x: str(-x), str.upper)
        _check(tuple(f"row{j}" for j in range(n)), lambda s: len(s) % 3, _falsey)
        _check(tuple(bytes((i % 31,)) for i in range(n)),
               lambda x: x[0] % 5, _falsey)
        _check(tuple((-1, -2, large, 0, -large)[i % 5] for i in range(n)),
               lambda x: x, lambda x: (x, _falsey(x)))

    uneven = tuple(range(150)) + (2, 7, 10, 12) * 77 + tuple(range(99, 250))
    _check(uneven, lambda x: str(x % 6), str.encode)
    _check(uneven[::-1], lambda x: x % 11, _falsey)
    _check(uneven, lambda x: x % 4, lambda x: _Record((x, None)))
    _check(uneven, lambda x: x, lambda x: x - 1)
    _check(uneven, lambda x: x, lambda x: x + 1)
    boundary = (b"red", b"tan") * 65536
    _equal(run(bytes.upper, bytes.lower, boundary), boundary)


if __name__ == "__main__":
    main()

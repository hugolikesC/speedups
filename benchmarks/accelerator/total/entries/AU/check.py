"""Check complete results and the per-value invocation budgets."""

from collections import Counter
import sys

from candidate import run


def _same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            _same(a, b)
    else:
        assert actual == expected


def _check(prepare, finish, items):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    raw_left, mid_left = Counter(items), Counter(mids)

    def first(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(x):
        assert mid_left[x] > 0
        mid_left[x] -= 1
        return finish(x)

    _same(run(first, second, items), expected)


def _falsey(x):
    return (None, False, (), 0, "", b"", (0, False, (None,)))[x % 7]


def main():
    _same(run(abs, str, ()), ())
    _same(run(abs, str, (-23,)), ("23",))
    _same(run(abs, str, (-3, 3)), ("3", "3"))
    _same(run(abs, str, (-3, 5)), ("3", "5"))
    _same(run(str.lower, len, ("BAY", "LAKE", "BAY")), (3, 4, 3))
    for n in (1, 2, 3, 7, 8, 9, 63, 64, 65, 511, 512, 513, 4097):
        unique = tuple(range(n))
        _check(abs, str, unique)
        _check(lambda x: x % 7, _falsey, unique[::-1])
        _check(lambda x: b"", len, unique)
        _check(str.upper, len, ("route",) * n)
        _check(int, _falsey, tuple(str(x % 13) for x in unique))
        _check(bytes.lower, bytes.upper, tuple(bytes([65 + x % 19]) for x in unique))

    mixed = tuple(i if i % 7 else -i for i in range(61)) + (4, -6, 0, 5, 1) * 230
    _check(lambda x: abs(x) % 9, _falsey, mixed)
    _check(lambda x: str(x % 11), str.upper, mixed[::-1])
    _check(lambda x: bytes([x % 7]), lambda b: _falsey(b[0]), mixed[::2] + mixed[1::2])
    modulus = sys.hash_info.modulus
    _check(abs, str, (-1, -2, 0, modulus, 3 * modulus, -modulus, 2**180) * 100)

    # An unsampled repeat is still a valid input.
    _check(lambda x: x if x < 64 or x % 64 == 0 else -1, str, tuple(range(4096)))
    _check(lambda x: x % 11, _falsey, tuple(i % 223 for i in range(513)))
    # A maximum-length gather, with two distinct final functions.
    full = tuple(range(16)) * 8192
    _same(run(abs, abs, full), full)
    _same(run(abs, lambda x: False, full), (False,) * len(full))
    print("PASS")


if __name__ == "__main__":
    main()

"""Differential checks and per-argument call budgets."""

from collections import Counter
from itertools import product
from sys import hash_info

from candidate import run


def check(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    raw_budget = Counter(items)
    mid_budget = Counter(prepared)

    def first(key):
        assert raw_budget[key] > 0
        raw_budget[key] -= 1
        return prepare(key)

    def second(key):
        assert mid_budget[key] > 0
        mid_budget[key] -= 1
        return finish(key)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    return actual


def main():
    assert check((), str, len) == ()
    assert check((b"north",), len, str) == ("5",)
    seats = (211, 307, 216, 307, 103, 210, 221, 320)
    assert check(seats, lambda x: x // 100, lambda v: f"S{v}") == (
        "S2", "S3", "S2", "S3", "S1", "S2", "S2", "S3")
    blanks = (None, False, (), 0, b"", "")
    check(tuple(range(-512, 512)), str, str.encode)
    check(tuple(range(2048)), lambda x: (x // 32) % 6, blanks.__getitem__)
    check((b"gate",) * 61, bytes.upper, lambda x: False)
    check(tuple(range(257)), lambda x: b"gate", lambda x: None)
    check((0, 1, 2, 3, 0, 1, 3, 2), str, str.encode)
    check(tuple(range(15)) * 21, lambda x: x % 6, blanks.__getitem__)
    check(tuple(i // 32 for i in range(8192)), lambda x: x // 32, str)
    clustered = tuple(str(v) for v in (7, 4, 7, 2) * 5 for _ in range(32))
    check(clustered, str.encode, lambda key: (key, False))
    irregular = b"a" * 37 + b"b" * 19 + b"a" * 82 + b"c" * 29
    check(tuple(irregular), lambda x: str(x % 2), str.encode)
    check(tuple("ABABXABAB"), str.encode, bytes.upper)
    ragged = (3,) * 16 + tuple(range(48)) + (4,) * 16 + tuple(range(48))
    check(ragged, lambda x: x % 6, blanks.__getitem__)
    check(tuple(range(130)) + (4, 9, 4) * 40, lambda x: x % 13, str)
    colliding = (-1, -2, 0, hash_info.modulus, -hash_info.modulus)
    check(colliding * 18 + (-1,), lambda x: -x, str)
    for bits in product((0, 1), repeat=8):
        check(bits, str, str.encode)
    boundary = (b"a", b"bb", b"ccc", b"dddd") * 32768
    assert run(len, blanks.__getitem__, boundary) == (False, (), 0, b"") * 32768


if __name__ == "__main__":
    main()

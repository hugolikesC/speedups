"""Check exact results, including the maximum batch and lookup boundaries."""

from collections import Counter
from sys import hash_info

from candidate import run


def same(got, expected):
    assert type(got) is type(expected)
    if type(expected) is tuple:
        assert len(got) == len(expected)
        for a, b in zip(got, expected):
            same(a, b)
    else:
        assert got == expected


def check(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    seen_raw, seen_keys = Counter(), Counter()

    def first(x):
        seen_raw[x] += 1
        return prepare(x)

    def second(x):
        seen_keys[x] += 1
        return finish(x)

    same(run(first, second, items), expected)
    for calls, supplied in ((seen_raw, items), (seen_keys, keys)):
        limits = Counter(supplied)
        assert calls.keys() == limits.keys()
        assert all(0 < count <= limits[x] for x, count in calls.items())


class Opaque:
    def __getattribute__(self, name):
        raise AssertionError("inspected a callback")

    def __call__(self, x):
        return x + 1


class Token:
    __slots__ = ()
    __hash__ = None


def main():
    def band(x):
        return str(x // 10)

    def mark(key):
        return "Bin " + key

    same(run(band, mark, (31, 39, 20, 31)), ("Bin 3", "Bin 3", "Bin 2", "Bin 3"))
    for n in (0, 1, 31, 32, 33, 509, 1025):
        check(tuple(range(n)), band, mark)
        check(tuple(range(n)), lambda x: x, lambda x: -x)

    answers = (None, False, (), 0, (False, None), b"", "")
    check(tuple(range(2053)), lambda x: x % 7, answers.__getitem__)
    check(tuple(range(2053)), lambda x: str(x // 100).encode(), lambda x: (x, len(x)))
    check(tuple((i % 7) for i in range(2053)), lambda x: x, answers.__getitem__)
    check(tuple(f"part{i // 72}" for i in range(1024)), str.upper, str.encode)
    check(tuple(str(i).encode() for i in range(1024)), lambda x: "single", len)
    check(tuple(range(500)) + (17,) * 700 + tuple(range(200, 900)), band, mark)

    # A lone exception to a constant run, and a broken cycle with a matching tail.
    check((b"aa",) * 111 + (b"ab",) + (b"aa",) * 911, bytes.upper, bytes.decode)
    check(("a", "b", "c") * 80 + ("a", "x", "c") + ("a", "b", "c") * 90,
          str.upper, str.encode)
    check(tuple(hash_info.modulus * (i % 9 - 4) for i in range(521)), abs, str)
    check((b"one",) * 131072, len, lambda x: None)
    check(tuple(range(-1024, 1024)), lambda x: x, abs)
    token = Token()
    check(tuple(range(1024)), lambda x: x % 5, lambda x: token)
    batch = (1, 3, 2) * 60
    same(run(Opaque(), Opaque(), batch), (3, 5, 4) * 60)
    same(run(lambda x: x, lambda x: x, batch), batch)


if __name__ == "__main__":
    main()

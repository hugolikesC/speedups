"""Check exact answers and argument budgets for both mapping stages."""

from collections import Counter
from sys import hash_info

from candidate import run


def check(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_left = Counter(items)
    key_left = Counter(keys)

    def first(x):
        assert raw_left[x] > 0
        raw_left[x] -= 1
        return prepare(x)

    def second(key):
        assert key_left[key] > 0
        key_left[key] -= 1
        return finish(key)

    got = run(first, second, items)
    assert type(got) is tuple and got == expected
    assert all(type(a) is type(b) for a, b in zip(got, expected))
    return len(items) - sum(raw_left.values()), len(items) - sum(key_left.values())


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared a final answer")

    def __bool__(self):
        raise AssertionError("tested a final answer")


class Transform:
    def __getattribute__(self, name):
        raise AssertionError("inspected a callback")

    def __call__(self, x):
        return x


def main():
    assert run(str, len, ()) == ()
    assert run(abs, str, (-7,)) == ("7",)
    # Orders 42 and 47 fill four whole cartons of ten, order 50 fills five.
    assert run(lambda n: n // 10, lambda q: f"{q} full", (42, 47, 50)) == (
        "4 full", "4 full", "5 full")

    for n in (0, 1, 31, 32, 33, 63, 64, 65, 1791, 1792, 8193):
        check(tuple(range(n)), lambda x: x - 1, str)
        check(("a", "bbb", "cc") * (n // 3) + ("d",) * (n % 3), len, str)

    raw = tuple(f"bin{i % 5}" for i in range(30) for _ in range(64 + i % 8))
    assert check(raw, str.encode, bytes.upper) == (5, 5)
    unique = tuple(range(4097))
    assert check(unique, lambda i: bytes([65 + i // 53 % 7]), bytes.lower) == (4097, 7)
    assert check(unique, lambda i: str(i % 5), str.upper) == (4097, 5)
    assert check(unique, lambda i: b"all", lambda key: ()) == (4097, 1)
    assert check((b"one",) * 131072, len, lambda key: False) == (1, 1)

    # A long first run followed by singletons exercises the switch to map.
    check(unique, lambda i: 0 if i < 192 else i, str)
    check((7,) * 513 + unique + (7,) * 900, lambda i: i % 13, str)
    check((0,) * 200 + (1,) + (0,) * 3800, str, str.upper)
    check(unique, lambda i: "x" if i != 4095 else "y", str.upper)
    late = check(tuple(range(10000)), lambda i: i if i < 192 else -1, str)
    assert late == (10000, 10000)
    colliding = (-1, -2) + tuple(i * hash_info.modulus for i in range(-5, 6))
    check(colliding * 140, abs, str)
    assert run(Transform(), Transform(), raw) == raw

    conversions = (int, str, lambda i: str(i).encode("ascii"))
    for encode in conversions:
        items = tuple(map(encode, range(513)))
        for convert in conversions:
            check(items, lambda x: convert((int(x) // 13) % 9), lambda y: (int(y),))

    false_values = (False, None, (), 0, b"", "")
    check(tuple(range(6)) * 300, str, lambda key: false_values[int(key)])
    opaque = Opaque()
    got = run(len, lambda n: opaque, (b"a", b"bb", b"c") * 100)
    assert len(got) == 300 and all(value is opaque for value in got)
    print("Two-stage result checks passed")


if __name__ == "__main__":
    main()

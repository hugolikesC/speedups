"""Differential checks and per-argument call budgets."""

from collections import Counter

from candidate import run


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("answer was tested for truth")


class Finish:
    def __getattribute__(self, name):
        raise AssertionError("callable attribute was inspected")

    def __call__(self, value):
        return Opaque()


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

    same(run(first, second, items), expected)
    return len(items) - sum(raw_left.values()), len(items) - sum(key_left.values())


def main():
    def bucket(x):
        return (x + 9) // 10

    def sign(value):
        return f"B{value:03d}"

    same(run(bucket, sign, (21, 22, 205, 310)), ("B003", "B003", "B021", "B031"))
    for size in (0, 1, 63, 64, 65, 8192):
        assert check(tuple(range(size)), str, str.encode) == (size, size)

    ids = tuple(range(4096))
    labels = (None, False, (), 0, "", b"", (False, (0,)))
    assert check(ids, lambda i: i // 128 % 7, labels.__getitem__) == (4096, 7)
    assert check(ids, lambda i: bytes([i % 7]), lambda x: labels[x[0]]) == (4096, 7)
    assert check(ids, lambda i: "fixed", lambda x: None) == (4096, 1)

    cartons = tuple(f"c{i // 4}" for i in ids)
    assert check(cartons, lambda x: int(x[1:]) % 7, labels.__getitem__) == (1024, 7)
    check(cartons[::-1], lambda x: int(x[1:]) // 64, sign)
    check(cartons, str.upper, str.encode)
    check((7, 2, 8, 2) * 150, bucket, sign)
    check((b"hot",) * 131072, bytes.upper, lambda x: False)
    check((b"hot",) * 200 + tuple(i.to_bytes(2, "big") for i in ids), bytes.hex, len)

    # Same integer hash, different values, plus very large keys.
    collisions = (-1, -2, -(1 << 130), 1 << 130)
    check(collisions * 200, str, str.encode)
    check(ids, lambda i: collisions[i % 4], str)

    # Both directions of a change in the frequency of prepared keys.
    assert check(ids, lambda i: i if i < 128 else 128, sign) == (4096, 4096)
    check(ids, lambda i: 0 if i < 128 else i, sign)
    check(ids, lambda i: i % 5 if i % 9 else i, sign)

    # Nothing may leak between two applications to the same values.
    check(ids, lambda i: i % 7, lambda v: ("left", v))
    check(ids, lambda i: i % 7, lambda v: ("right", v))
    for prepare in (lambda x: x % 3, lambda x: x // 48, str):
        values = run(prepare, Finish(), ids)
        assert len(values) == len(ids) and all(type(v) is Opaque for v in values)


if __name__ == "__main__":
    main()
    print("Map equivalence and call budgets passed.")

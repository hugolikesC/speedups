"""Check both scatter stages against direct mapping and per-value budgets."""

from collections import Counter
from candidate import run


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_left = Counter(items)
    mid_left = Counter(middle)

    def first(key):
        raw_left[key] -= 1
        assert raw_left[key] >= 0
        return prepare(key)

    def last(key):
        mid_left[key] -= 1
        assert mid_left[key] >= 0
        return finish(key)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    return actual


def shared_results():
    # Both levels of grouping should be useful in the same call.
    raw_calls = []
    label_calls = []

    def prepare(key):
        raw_calls.append(key)
        return bytes((65 + key % 3,))

    def finish(label):
        label_calls.append(label)
        return label * 2048

    items = tuple(i % 96 for i in range(4096))
    actual = run(prepare, finish, items)
    patterns = (b"A" * 2048, b"B" * 2048, b"C" * 2048)
    assert actual == tuple(patterns[key % 3] for key in items)
    assert sorted(raw_calls) == list(range(96))
    assert sorted(label_calls) == [b"A", b"B", b"C"]


def main():
    assert check((), len, str) == ()
    assert check((b"four",), len, str) == ("4",)
    rows = ("east", "a", "west", "two", "east")
    assert check(rows, len, lambda n: n * n) == (16, 1, 16, 9, 16)
    shared_results()

    answers = (None, False, 0, (), "", b"")
    for n in (1, 23, 24, 25, 98, 99, 100, 101, 1031):
        check(tuple(range(n)), str, lambda x: b"label " + x.encode("ascii"))
        check(tuple(range(n)), lambda i: i % 6, answers.__getitem__)
        check(("one",) * n, len, lambda x: ())

    check((-1, -2) * 1024, lambda i: i, lambda i: None if i == -1 else False)
    check(tuple(i % 151 for i in range(3500)), lambda i: b"%d" % (i % 13), len)
    check(tuple("part%d" % (i % 47) for i in range(1705)), str.upper, tuple)
    check(tuple(b"row%d" % i for i in range(933)), lambda b: b[3:5], bytes.hex)
    check(tuple(str(i) if i % 5 == 0 else "common" for i in range(1700)), len, str)
    check(tuple(range(511)) + (3,) * 1800, lambda x: x % 19, str)

    # The first gather misses the last key. Its prepared value also occurs
    # among the earlier keys. The inner gather has its own unseen value.
    almost = tuple(i % 24 for i in range(4095)) + (600,)
    check(almost, lambda i: int(i == 23), answers.__getitem__)
    check(almost[::-1], lambda i: int(i != 5), answers.__getitem__)
    check(tuple(range(4096)), lambda i: "x" if i == 4095 else "y", str.upper)

    # Dense sample in a mostly unique request, and the converse.
    mixed = tuple(0 if i < 64 or i % 64 == 0 else i for i in range(4096))
    check(mixed, lambda i: i, str)
    check(tuple(i if x == 0 else 0 for i, x in enumerate(mixed)), str, len)

    # Largest allowed call, with opaque output components that cannot be hashed.
    class Token:
        __slots__ = ()
        __hash__ = None

    first, second = (Token(), b"x" * 2048), (Token(), b"y" * 2048)
    data = (b"A", b"BB", b"C", b"DD") * 32768
    actual = run(len, lambda size: first if size == 1 else second, data)
    assert type(actual) is tuple and actual == (first, second) * 65536
    assert run(len, lambda size: False, data[:128]) == (False,) * 128
    print("Bulk lookup checks passed.")


if __name__ == "__main__":
    main()

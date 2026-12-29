"""Check both callback budgets and the ordered output of each job."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish, once=False):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    starts, ends = Counter(), Counter()

    def first(item):
        starts[item] += 1
        return prepare(item)

    def last(value):
        ends[value] += 1
        return finish(value)

    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert starts <= Counter(items) and ends <= Counter(middle)
    if once:
        assert starts == dict.fromkeys(items, 1)
        assert ends == dict.fromkeys(middle, 1)


def identity(x):
    return x


def periodic():
    # Try every distance around the sampling cutoff and square boundaries.
    for n in (31, 32, 33, 48, 49, 50, 121):
        for period in range(1, n):
            keys = tuple(i % period for i in range(n))
            verify(keys, identity, str, once=True)
            verify(tuple(range(n)), keys.__getitem__, str, once=True)

    # No adjacent repeats. The second level repeats inside the first period.
    rows = tuple(range(2018)) * 3
    verify(rows, lambda x: str(x % 1009), str.upper, once=True)
    verify(tuple(range(2018)), lambda x: str(x % 1009).encode(), len, once=True)


def main():
    verify((), identity, identity, once=True)
    verify(("teal",), str.encode, len, once=True)
    assert run(len, lambda n: n * 10, ("row", "a", "row", "box")) == (30, 10, 30, 30)
    verify(tuple(range(-2300, 2300)), str, str.encode, once=True)
    verify((b"tag",) * 4097, bytes.decode, lambda s: (), once=True)
    verify(tuple(range(1000)), lambda i: "one", lambda s: False, once=True)
    verify((-1, -2, 1 << 500, 0, -1, -2) * 109, identity, lambda x: (x, x + 1))
    mixed = ("aa",) * 139 + tuple(str(i) for i in range(901)) + ("x", "aa", "zz") * 223
    verify(mixed, len, lambda n: n * 3)
    replies = (None, False, (), 0, b"", "")
    verify(tuple(range(6)) * 221, identity, replies.__getitem__, once=True)
    verify((b"a", b"b", b"cc", b"ddd") * 32768, len, replies.__getitem__, once=True)
    periodic()

    # All sampled keys differ. The repeated zero is invisible in both variants.
    sparse = tuple(i + 1 if i < 100 or i >= 9900 or i % 100 == 0 else 0
                   for i in range(10000))
    verify(sparse, identity, lambda i: (i, -i))
    verify(tuple(range(10000)), sparse.__getitem__, str)
    print("PASS ordered answers, exact types, callback bounds, periodic and hidden repeats")


if __name__ == "__main__":
    main()

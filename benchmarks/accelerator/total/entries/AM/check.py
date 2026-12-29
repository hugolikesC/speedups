"""Exercise both lookup levels against direct evaluation and call budgets."""

from collections import Counter
from candidate import run


def verify(items, prepare, finish):
    prepared = tuple(map(prepare, items))
    expected = tuple(map(finish, prepared))
    first, second = Counter(), Counter()

    def load(x):
        first[x] += 1
        return prepare(x)

    def display(x):
        second[x] += 1
        return finish(x)

    actual = run(load, display, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert first.keys() == set(items) and second.keys() == set(prepared)
    assert not (first - Counter(items))
    assert not (second - Counter(prepared))
    return first, second


def flags(x):
    return (None, False, (), 0, "", b"")[x % 6]


def main():
    verify((), int, flags)
    verify((b"05",), int, flags)
    codes = (b"crate/3", b"bag/1", b"box/3")
    assert run(lambda x: int(x[-1:]), lambda x: 10 * x, codes) == (30, 10, 30)
    for n in (2, 31, 32, 33, 100, 1023, 1024, 1025, 4097):
        verify(tuple(range(n)), str, len)
        verify(tuple(range(n)), lambda x: x % 6, flags)

    # Prefix contains no repeated intermediates, but the rest of the job does.
    _, calls = verify(tuple(range(4096)), lambda x: x % 257, flags)
    assert sum(calls.values()) == 4096
    # A dense sample covers the entire vocabulary except a late newcomer.
    ids = tuple(range(2048))
    _, calls = verify(ids, lambda i: i % 3 if i < 2047 else 5, flags)
    assert calls == Counter((0, 1, 2, 5))
    _, calls = verify(ids, lambda i: i % 43, flags)
    assert len(calls) == 43 and max(calls.values()) == 1
    _, calls = verify(ids, lambda i: b"same", lambda v: ())
    assert calls == {b"same": 1}

    # Shared raw IDs plus additional sharing between different IDs.
    rows = tuple(str(i % 29) for i in range(3072))
    verify(rows, int, flags)
    verify(rows[::-1], lambda x: int(x) % 4, flags)
    verify(rows[::2] + rows[1::2], lambda x: (int(x) % 3).to_bytes(1, "big"), len)
    changing = tuple(i % 16 for i in range(100)) + tuple(range(300, 400)) * 5
    verify(changing, lambda x: x % 3 if x < 16 else x, flags)
    verify((0,) * 64 + ids, str, len)
    verify(tuple(i % 8 for i in range(96)) + ids, lambda x: x // 4, flags)
    verify(ids, lambda x: x % 40 if x < 90 else x, flags)
    verify((b"1",) * 92 + (b"2",) + (b"1",) * 2, int, flags)
    verify(tuple(range(400)), lambda i: i % 37 if i < 40 else i, flags)
    verify(tuple(i % 37 for i in range(40)) + tuple(range(40, 400)), str, len)
    verify((-1, -2, 0, 1 << 150, -1, -2) * 200, lambda x: x, flags)
    verify(tuple(range(2000)), lambda x: (-1, -2)[x % 2], flags)
    # Vary the mapping between raw order and prepared order across all types.
    for encode in (int, str, lambda i: str(i).encode("ascii")):
        for convert in (int, str, lambda i: str(i).encode("ascii")):
            keys = tuple(encode((i * 13 + i // 17) % 19) for i in range(781))
            verify(keys, lambda x: convert(int(x) % 5), lambda y: (int(y), None))
    first, second = verify((7,) * 131072, lambda x: x, flags)
    assert first == second == {7: 1}
    assert run(int, lambda x: None, rows) == (None,) * len(rows)
    assert run(int, lambda x: False, rows) == (False,) * len(rows)
    print("Passed ordered values, exact types, stage budgets and boundary cases.")


if __name__ == "__main__":
    main()

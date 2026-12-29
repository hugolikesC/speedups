"""Check ordered results and both logical callback budgets."""

from collections import Counter
from sys import hash_info

from candidate import run


class Marker:
    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        return type(other) is Marker

    def __bool__(self):
        raise AssertionError("inspected an answer")


def verify(items, prepare, finish):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    raw_budget = Counter(items)
    mid_budget = Counter(mids)

    def first(key):
        assert type(key) is type(items[0])
        raw_budget[key] -= 1
        assert raw_budget[key] >= 0
        return prepare(key)

    def second(key):
        assert type(key) is type(mids[0])
        mid_budget[key] -= 1
        assert mid_budget[key] >= 0
        return finish(key)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for x, y in zip(actual, expected):
        assert type(x) is type(y) and x == y
    return len(items) - sum(raw_budget.values()), len(items) - sum(mid_budget.values())


def main():
    def label(tray):
        return f"Tray {tray + 1}"

    tickets = (13, 1, 11, 20) * 8
    assert run(lambda x: x // 10, label, tickets) == ("Tray 2", "Tray 1", "Tray 2", "Tray 3") * 8
    assert verify((), str, len) == (0, 0)
    assert verify((7,), str, len) == (1, 1)

    results = (None, False, 0, (), "", b"", Marker(), ("x", 1))

    def render(value):
        return results[value % len(results)]

    encodings = (int, str, lambda value: str(value).encode("ascii"))
    for source in encodings:
        records = tuple(source(i % 37) for i in range(511))
        for target in encodings:
            verify(records, lambda x: target(int(x) % 7), lambda y: render(int(y)))

    for n in (2, 15, 16, 17, 63, 64, 65, 127, 128, 129, 1023, 1024, 1025):
        verify(tuple(range(n)), str, str.encode)
        verify(tuple(i % 7 for i in range(n)), lambda x: x % 3, render)
        verify((b"one",) * n, bytes.decode, lambda x: ())
        verify(tuple(range(n)), lambda x: 0, render)

    unique = tuple(range(4096))
    assert verify(unique, lambda i: i % 17, render) == (4096, 17)
    assert verify(unique, lambda i: b"one", lambda x: False) == (4096, 1)
    verify(tuple(map(str, unique[::-1])), lambda s: str(int(s) % 23), str.upper)
    mixed = (1, 2, 3, 1) * 97 + tuple(range(500)) + (2,) * 900
    verify(mixed[::2] + mixed[1::2], lambda i: i // 23, render)

    # An almost complete gather discovers an unsampled last new key.
    def late(i):
        return 2 if i == 4031 else i % 2

    assert verify(unique, late, render) == (4096, 3)
    assert verify(tuple(map(late, unique)), lambda i: i // 2, render) == (3, 2)
    verify((0,) * 4031 + (1,) + (0,) * 64, str, len)
    # Both stages need a repair, with one intermediate common to both groups.
    two_levels = tuple(80 if i == 16255 else i % 80 for i in range(16384))
    assert verify(two_levels, lambda i: 2 if i == 71 else i % 2, render) == (81, 3)

    def hidden(i):
        return i if i < 64 or i >= 4032 or i % 64 == 0 else -1

    assert verify(unique, hidden, render) == (4096, 4096)
    repair = tuple(i % 2 if hidden(i) != -1 else i % 13 for i in unique)
    assert verify(repair, lambda i: i % 5, render) == (13, 5)
    m = hash_info.modulus
    verify((-1, -2, 0, m, -m, m + 1, 1) * 83, str, str.encode)
    verify(unique, lambda i: (i % 11) * m, lambda value: value // m)
    boundary = (b"aa", b"bbb", b"c", b"dd") * 32768
    assert verify(boundary, len, render) == (4, 3)
    verify(boundary, len, lambda n: (n, "new"))


if __name__ == "__main__":
    main()

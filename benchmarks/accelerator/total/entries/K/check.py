"""Check the two-stage map against the complete direct execution."""

from collections import Counter

from candidate import run


def verify(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    front, back = Counter(), Counter()

    def read(item):
        front[item] += 1
        return prepare(item)

    def complete(key):
        back[key] += 1
        return finish(key)

    actual = run(read, complete, items)
    assert type(actual) is tuple and actual == expected
    assert all(type(x) is type(y) for x, y in zip(actual, expected))
    assert not (front - Counter(items)) and not (back - Counter(keys))
    return front, back


class Convert:
    def __getattribute__(self, name):
        raise AssertionError("callback metadata requested")

    def __call__(self, key):
        return key + 3


def main():
    assert run(int, str, ()) == ()
    assert run(int, str, (b"23",)) == ("23",)
    answers = (False, 0, (), None, "", b"")
    rows = ("A1", "B1", "A1", "C0", "C0", "D2")

    def read(row):
        return int(row[-1])

    assert run(read, answers.__getitem__, rows) == (0, 0, 0, False, False, ())
    front, back = verify(rows, read, answers.__getitem__)
    assert sum(front.values()) == 4 and sum(back.values()) == 3
    verify((-1, -2) * 100, int, str)
    for pair in ((1, 1), (1, 3), (1, 2)):
        front, back = verify(pair, lambda i: i % 2, answers.__getitem__)
        assert sum(front.values()) == len(set(pair))
        assert sum(back.values()) == len({i % 2 for i in pair})

    for n in (2, 3, 63, 64, 65, 256, 4097):
        items = tuple(range(n))
        verify(items, str, str.encode)
        _, back = verify(items, lambda i: i % 6, answers.__getitem__)
        assert len(back) == min(n, 6)
    verify((b"a", b"b") * 100 + (b"rare",), len, lambda n: (n,))
    _, back = verify((1, 3, 5), lambda i: i % 2, lambda k: None)
    assert back == {1: 1}

    items = tuple(range(1024))
    # A rare unsampled key should not make earlier answers run twice.
    _, back = verify(items, lambda i: 5 if i == 1023 else i % 5, answers.__getitem__)
    assert back == dict.fromkeys(range(6), 1)
    _, back = verify(items, lambda i: i // 24, str)
    assert sum(back.values()) == 43
    assert run(lambda i: i // 24, Convert(), items) == tuple(i // 24 + 3 for i in items)
    mixed = items + (2000,) * 2048
    front, back = verify(mixed, lambda i: bytes((i // 24,)), bytes.hex)
    assert sum(front.values()) == 1025 and sum(back.values()) == 44

    # Every repeated intermediate lies between sample positions.
    records = tuple(range(4096))
    _, back = verify(records, lambda i: -1 if i % 6 == 2 else i, str)
    assert back[-1] == len(range(2, len(records), 6))
    assert run(len, lambda k: (), (b"roll",) * 131072) == ((),) * 131072
    print("Checks passed.")


if __name__ == "__main__":
    main()

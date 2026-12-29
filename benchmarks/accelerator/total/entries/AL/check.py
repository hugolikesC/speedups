"""Check values, types and per-argument callback budgets."""

from collections import Counter

from candidate import run


def check(prepare, finish, items):
    mids = tuple(map(prepare, items))
    expected = tuple(map(finish, mids))
    raw_calls, mid_calls = Counter(), Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def second(x):
        mid_calls[x] += 1
        return finish(x)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(x) is type(y) and x == y for x, y in zip(actual, expected))
    assert raw_calls <= Counter(items) and mid_calls <= Counter(mids)
    return sum(raw_calls.values()), sum(mid_calls.values())


def main():
    labels = ("A03", "B14", "C03")
    assert run(lambda s: int(s[1:]), lambda i: i * 10 + 5, labels) == (35, 145, 35)
    assert check(abs, str, ()) == (0, 0)
    assert check(int, str, (b"29",)) == (1, 1)
    assert check(int, bool, ("0", "0")) == (1, 1)
    assert check(abs, str, (-1, -2)) == (2, 2)
    for n in (3, 16, 63, 64, 65, 257, 512, 513, 4099):
        assert check(str, int, tuple(range(n))) == (n, n)
    assert check(int, lambda x: None, (b"3",) * 131072) == (1, 1)

    false_values = (None, False, (), 0, "", b"")
    finish = false_values.__getitem__
    assert check(int, finish, (b"1", b"0", b"2") * 500) == (3, 3)
    unique = tuple(range(4096))
    assert check(lambda x: x % 6, finish, unique) == (4096, 6)
    assert check(lambda x: b"shared", bytes.upper, unique) == (4096, 1)
    rows = tuple(str(i) for i in range(96) for _ in range(16))
    assert check(lambda x: int(x) % 6, finish, rows) == (96, 6)
    groups = tuple(i // 4 for i in unique)
    assert check(str, int, groups) == (1024, 1024)
    assert check(lambda x: x % 6, finish, groups) == (1024, 6)
    check(lambda x: bytes([x % 13]), bytes.hex,
          tuple(i if i % 3 else -1 for i in unique))
    check(lambda x: -1 - x % 2, str, unique)
    check(int, abs, (-1, -2) * 500)

    # Misleading samples in both directions, including one late outlier.
    check(int, str, (2,) * 2900 + (7,) + (2,) * 30)
    check(lambda x: 1 if x == 2900 else 0, finish, unique)
    check(int, abs, (0,) * 256 + unique)
    check(lambda x: 0 if x < 256 else x, int, unique)
    check(lambda x: x if x < 256 else 0, int, unique)
    print("All total-map checks passed.")


if __name__ == "__main__":
    main()

"""Assertions for both levels of reuse and their per-value call limits."""

from collections import Counter

from candidate import run


def _check(prepare, finish, items):
    raw = Counter()
    done = Counter()

    def first(item):
        raw[item] += 1
        return prepare(item)

    def last(key):
        done[key] += 1
        return finish(key)

    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    actual = run(first, last, items)
    assert type(actual) is tuple and len(actual) == len(items)
    assert all(type(a) is type(b) and a == b for a, b in zip(actual, expected))
    assert raw <= Counter(items) and done <= Counter(middle)
    return sum(raw.values()), sum(done.values())


def _bytes(x):
    return b"%d" % x


def _token(x):
    return (None, False, 0, (), b"", "", frozenset())[x % 7]


def _small():
    assert _check(int, _token, ()) == (0, 0)
    assert _check(int, _token, (b"1",)) == (1, 1)

    def section(row):
        return row.partition("/")[0]

    rows = ("tools/04", "paper/12", "tools/09", "tools/04")
    assert run(section, str.upper, rows) == ("TOOLS", "PAPER", "TOOLS", "TOOLS")
    assert run(section, str.upper, rows * 64) == ("TOOLS", "PAPER", "TOOLS", "TOOLS") * 64
    _check(section, str.upper, rows * 64)


def _frequencies():
    for n in (2, 15, 31, 32, 33, 64, 127, 300, 1025, 4097):
        _check(str, str.upper, tuple(range(n)))
        _check(int, _token, ("14",) * n)
        _check(_bytes, bytes.upper, tuple((i * 7) % 23 for i in range(n)))

    for encode in (int, str, _bytes):
        rows = tuple(encode(i) for i in range(1500))
        for project in (int, str, _bytes):
            def prepare(item):
                return project(int(item) % 7)

            assert _check(prepare, int, rows) == (1500, 7)
            _check(prepare, int, rows[::2] + rows[1::2][::-1])
            _check(prepare, int, rows[:75] * 20)

    # The last intermediate is missing from a dense prefix.
    keys = tuple(range(1000))
    assert _check(lambda i: 6 if i == 999 else i % 2, _token, keys) == (1000, 3)
    _check(lambda i: min(100, i), _token, keys)
    _check(lambda i: i if i > 500 else 0, _token, keys)
    # A rare raw key may also share its intermediate with a sampled key.
    rows = (b"2", b"3") * 490 + (b"8",) + (b"2", b"3") * 9
    _check(lambda x: int(x) % 2, _token, rows)
    _check(int, _token, rows[::-1])


def _bounds():
    _check(int, _token, (-1, -2, 1 << 181, -(1 << 179)) * 80)
    assert _check(int, _token, tuple(range(8)) * 16384) == (8, 8)
    assert _check(int, _token, (b"4",) * 131072) == (1, 1)
    assert _check(lambda i: i % 7, _token, tuple(range(4096))) == (4096, 7)


if __name__ == "__main__":
    _small()
    _frequencies()
    _bounds()
    print("PASS exact tuples, per-key call budgets, misses and boundary cases")

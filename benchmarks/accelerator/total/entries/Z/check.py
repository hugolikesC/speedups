"""Independent results and per-argument callback budgets."""

from collections import Counter

from candidate import run


def checked(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, middle_calls = Counter(), Counter()

    def first(key):
        raw_calls[key] += 1
        return prepare(key)

    def second(key):
        middle_calls[key] += 1
        return finish(key)

    result = run(first, second, items)
    assert type(result) is tuple and len(result) == len(expected)
    for got, want in zip(result, expected):
        assert type(got) is type(want) and got == want
    assert raw_calls <= Counter(items)
    assert middle_calls <= Counter(middle)
    return raw_calls, middle_calls


def identity(x):
    return x


def main():
    checked((), identity, identity)
    checked(("solo",), str.encode, bytes.upper)
    checked((b"u",) * 20, bytes.upper, lambda x: ())
    checked(tuple(range(4097)), lambda i: str(i).encode(), bytes.decode)

    def section(row):
        return row[:1].encode("ascii")

    def flag(code):
        return {b"A": None, b"B": False, b"C": (), b"D": 0}[code]

    labels = ("A1", "B1", "D2", "A3", "C4", "D2", "B1", "B3", "A1")
    expected = (None, False, 0, None, (), 0, False, False, None)
    got = run(section, flag, labels)
    assert got == expected and tuple(map(type, got)) == tuple(map(type, expected))
    checked(labels, section, flag)

    # Every binary arrangement at the first size that uses both reductions.
    for mask in range(256):
        bits = tuple((mask >> i) & 1 for i in range(8))
        checked(bits, str, str.encode)
        checked(tuple(range(8)), bits.__getitem__, bool)

    # Exactly repeated cycles, including a partial final one.
    for period in (2, 3, 9, 37, 101, 503):
        cycle = tuple(range(period))
        raw = cycle * 4 + cycle[:period // 2]
        first, _ = checked(raw, str, str.encode)
        assert first == Counter(cycle)
        _, second = checked(tuple(range(len(raw))), lambda i: i % period, str)
        assert second == Counter(cycle)

    # A cycle may have duplicates internally. A late edit must break a cycle.
    chunk = (7, -1, -2, 9, -2, -1, 0, -2)
    rows = chunk * 31 + chunk[:4]
    checked(rows, lambda x: x % 3, lambda x: (False, x))
    checked(rows[:-1] + (10**100,), identity, lambda x: (x, None))
    checked((b"ok", b"ok", b"ok", b"end") * 113, len, str)
    checked(tuple(range(99)) + (0,), identity, str)

    # These repetitions lie between the sampled positions.
    def hidden(i):
        return i if i < 10 or i >= 90 or i % 10 == 0 else -1

    checked(tuple(range(100)), hidden, lambda x: x + 1)

    # Exercise full-size ordered gathering, with a nonperiodic final item.
    boundary = tuple(range(31)) * 4228 + (0, 1, 2, 999)
    assert len(boundary) == 131072
    checked(boundary, lambda x: x % 5, lambda x: (None, False, (), 0, b"")[x])


if __name__ == "__main__":
    main()

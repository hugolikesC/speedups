"""Full outputs, exact types and per-argument call bounds."""

from collections import Counter

from candidate import run


class UnhashableTuple(tuple):
    __slots__ = ()
    __hash__ = None


def identity(value):
    return value


def answer(key):
    return (None, False, (), 0, "", b"", UnhashableTuple((3,)))[int(key) % 7]


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    raw_calls, prepared_calls = Counter(), Counter()

    def first(key):
        raw_calls[key] += 1
        return prepare(key)

    def second(key):
        prepared_calls[key] += 1
        return finish(key)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted
    assert raw_calls <= Counter(items)
    assert prepared_calls <= Counter(middle)
    return sum(raw_calls.values()), sum(prepared_calls.values())


def as_bytes(value):
    return str(value).encode("ascii")


def main():
    assert check((), identity, answer) == (0, 0)
    assert check((1,), identity, answer) == (1, 1)
    seconds = (121, 166, 240, 61, 192, 299, 119, 62)
    assert run(lambda s: s // 60, lambda m: f"{m} min", seconds) == (
        "2 min", "2 min", "4 min", "1 min", "3 min", "4 min", "1 min", "1 min")

    assert check((2,) * 2111, str, answer) == (1, 1)
    assert check(tuple(range(4097)), lambda x: b"3", answer) == (4097, 1)
    assert check(tuple(range(5001)), str, answer) == (5001, 5001)
    assert check((92, 7, 11) * 1500, as_bytes, answer) == (3, 3)
    assert check(tuple(range(8192)), lambda x: as_bytes(x % 23), answer) == (8192, 23)
    assert check(tuple(range(8)) * 16384, lambda x: x % 3, answer) == (8, 3)

    # The five-key prepared cycle restarts when the 64-key raw cycle does.
    nested = tuple(i % 64 for i in range(8191))
    assert check(nested, lambda x: x % 5, identity) == (64, 5)

    # A changed final position defeats the proposed cycle at either stage.
    almost = tuple(range(8)) * 16383 + (0, 1, 2, 3, 4, 5, 6, 2)
    assert check(almost, lambda x: x % 3, answer) == (8, 3)
    assert check(tuple(range(4096)), lambda i: -2 if i == 4095 else i % 2 - 2,
                 identity) == (4096, 2)

    for raw_type in (identity, str, as_bytes):
        for intermediate in (identity, str, as_bytes):
            items = tuple(raw_type(i % 97) for i in range(6400))
            assert check(items, lambda x: intermediate(int(x) % 7), answer) == (97, 7)
    for n in (2, 7, 8, 9, 63, 64, 65, 2047, 2048, 2049):
        mixed = tuple(i if i < n // 3 else -(i % 5) for i in range(n))
        check(mixed, lambda x: x % 13, answer)
        check(mixed[::-1], lambda x: x % 13, lambda key: (key, False))
    check((-1, -2, 0, 2**61 - 1, 2**2048) * 500, identity, lambda x: x + 1)

    # Every repeated prepared key falls between sampled positions.
    def hidden(i):
        if i < 64 or i >= 4032 or i % 64 < 2:
            return i + 1
        return 0

    assert check(tuple(range(4096)), hidden, answer) == (4096, 4096)
    print("Passed exact outputs, call bounds, both grouping stages and the sample miss")


if __name__ == "__main__":
    main()

"""Differential checks and per-value callback budgets."""

from collections import Counter

from candidate import run


def identity(value):
    return value


def ticket(key):
    return (None, False, 0, (), b"", "", ("pack", False))[int(key) % 7]


def check_case(items, prepare, finish):
    keys = tuple(map(prepare, items))
    expected = tuple(map(finish, keys))
    raw_calls = Counter()
    key_calls = Counter()

    def first(item):
        raw_calls[item] += 1
        return prepare(item)

    def second(key):
        key_calls[key] += 1
        return finish(key)

    actual = run(first, second, items)
    assert type(actual) is tuple and len(actual) == len(items)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted
    assert raw_calls <= Counter(items)
    assert key_calls <= Counter(keys)
    return sum(raw_calls.values()), sum(key_calls.values())


class Opaque:
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("inspected an answer")

    def __eq__(self, other):
        raise AssertionError("compared answers")


def check():
    assert run(lambda x: (x + 5) // 6, str, (2, 11, 6, 0, 7)) == ("1", "2", "1", "0", "2")
    assert check_case((), str, len) == (0, 0)
    assert check_case((123,), str, len) == (1, 1)
    for n in (2, 31, 63, 64, 65, 127, 256, 257, 1024):
        check_case(tuple(range(n)), str, ticket)
        check_case(tuple(range(n)), lambda x: x % 7, ticket)
    assert check_case((b"2",) * 64, int, ticket) == (1, 1)

    # Both grouping stages apply. The raw and prepared key types differ.
    mixed = tuple(str(i % 19).encode("ascii") for i in range(2048))
    assert check_case(mixed, lambda x: str(int(x) // 4), ticket) == (19, 5)
    opaque = run(lambda x: int(x) // 4, lambda key: Opaque(), mixed)
    assert len(opaque) == len(mixed) and all(type(x) is Opaque for x in opaque)
    repeated = tuple(str(i % 83) for i in range(8192))
    assert check_case(repeated, int, ticket) == (83, 83)
    distinct = tuple(range(4096))
    assert check_case(distinct, lambda x: str(x % 7).encode("ascii"), ticket) == (4096, 7)
    check_case(tuple(i if i % 5 == 0 else i % 9 for i in distinct), str, ticket)
    check_case((-1, -2) * 300, identity, ticket)
    check_case(distinct, lambda x: -1 if x % 2 else -2, ticket)

    # Misleading samples, a change in frequency, and the grouping boundary.
    sparse = tuple(0 if i % 64 == 0 else i for i in distinct)
    check_case(sparse, lambda x: 0 if x < 64 else x, ticket)
    check_case(distinct, lambda x: min(x, 63), ticket)
    for count in (96, 97):
        check_case((0,) * (129 - count) + tuple(range(1, count)), identity, ticket)

    # Maximum batch with unique inputs and a single prepared value.
    calls = []

    def constant(key):
        calls.append(key)
        return False

    result = run(lambda x: x // 131072, constant, tuple(range(131072)))
    assert len(result) == 131072 and all(x is False for x in result)
    assert calls == [0]


if __name__ == "__main__":
    check()
    print("OK - exact values, order, callback bounds and grouping boundaries")

"""Compare complete tuples and bound calls per input at both stages."""

from collections import Counter

from candidate import run


class Card(tuple):
    __slots__ = ()
    __hash__ = None

    def __bool__(self):
        raise AssertionError("tested a result for truth")


def same(actual, expected):
    assert type(actual) is type(expected)
    if type(expected) is tuple:
        assert len(actual) == len(expected)
        for a, b in zip(actual, expected):
            same(a, b)
    else:
        assert actual == expected


def check(items, prepare, finish):
    raw_calls = Counter()
    prepared_calls = Counter()

    def first(x):
        raw_calls[x] += 1
        return prepare(x)

    def second(x):
        prepared_calls[x] += 1
        return finish(x)

    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    actual = run(first, second, items)
    same(actual, expected)
    assert raw_calls <= Counter(items)
    assert prepared_calls <= Counter(middle)
    return raw_calls, prepared_calls


def classify(value):
    return (None, False, (), 0, (value, "ok"))[value % 5]


def main():
    same(run(int, classify, ("0", "4", "1", "2", "3")), (None, (4, "ok"), False, (), 0))
    check((), int, classify)
    check(("3",), int, classify)
    check(tuple(range(4097)), str, str.upper)
    check(tuple(range(1024)), lambda x: x // 2, classify)
    check(tuple(range(1, 1000)) + (1,), str, str.lower)
    check((-1, -2, -1, -2) * 121, int, classify)
    check((b"1", b"12", b"7") * 300, int, classify)
    check((2**100, -(2**100), 4) * 50, str, str.upper)
    check(tuple(str(x % 41) for x in range(1400)), lambda x: int(x) % 3, classify)
    check(tuple(range(3000)), lambda x: str(x % 7).encode("ascii"), bytes.upper)
    check(("01", "1", "02", "2") * 75, int, lambda x: Card((x, None)))
    for n in (15, 16, 17, 63, 64, 65, 255, 256, 257):
        check(tuple(i % 9 for i in range(n)), lambda x: x // 3, classify)

    # A constant stage can be resolved once, including false-valued results.
    a, b = check((b"9",) * 401, int, lambda x: ())
    assert a == {b"9": 1} and b == {9: 1}
    a, b = check(tuple(range(401)), lambda x: "one", lambda x: False)
    assert len(a) == 401 and b == {"one": 1}

    # A rare key outside the sample forces the ordered lookup to recover.
    late = ("0", "1") * 511 + ("0", "2")
    a, b = check(late, int, classify)
    assert a == {"0": 1, "1": 1, "2": 1}
    _, b = check(tuple(range(len(late))), lambda x: int(late[x]), classify)
    assert b == {0: 1, 1: 1, 2: 1}
    a, _ = check(("2",) * 509 + ("3",) + ("2",) * 514, int, classify)
    assert a == {"2": 1, "3": 1}

    # Large argument tuples and positional reconstruction at the upper bound.
    edge = (b"oak", b"ash", b"ash", b"oak") * 32768
    assert run(bytes.upper, bytes.lower, edge) == edge


if __name__ == "__main__":
    main()

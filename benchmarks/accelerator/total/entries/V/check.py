"""Check results and per-key callback budgets against the logical map."""

from collections import Counter

from candidate import run


def check(items, prepare, finish):
    middle = tuple(map(prepare, items))
    expected = tuple(map(finish, middle))
    first = Counter(items)
    second = Counter(middle)

    def spend_raw(value):
        assert first[value] > 0
        first[value] -= 1
        return prepare(value)

    def spend_prepared(value):
        assert second[value] > 0
        second[value] -= 1
        return finish(value)

    actual = run(spend_raw, spend_prepared, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted
    return len(items) - sum(first.values()), len(items) - sum(second.values())


def box(item):
    return item // 100


def sign(value):
    return f"Bin {value:02d}"


class Blank:
    __slots__ = ()
    __hash__ = None


def main():
    assert run(box, sign, (711, 703, 315)) == ("Bin 07", "Bin 07", "Bin 03")
    check((), box, sign)
    check((42,), box, sign)
    for n in (2, 7, 8, 15, 16, 17, 127, 128, 129, 513, 8192):
        values = tuple(range(n))
        check(values, str, str.encode)
        check(values, box, sign)
        check(values[::-1], lambda x: x % 23, lambda x: (None, False, (), 0, b"")[x % 5])
        check(tuple(str(i % 51) for i in values), int, box)

    assert check(tuple(range(4096)), lambda i: i % 7, sign) == (4096, 7)
    assert check((712, 713) * 300, box, sign) == (2, 1)
    assert check(tuple(range(16)) * 300, box, sign) == (16, 1)
    assert check((b"reel",) * 131072, bytes.upper, bytes.decode) == (1, 1)
    blank = Blank()
    check(tuple(range(1000)), box, lambda key: blank)

    # One late key forces the initial table to be extended at either stage.
    check((12,) * 1234 + (999,), box, sign)
    check(tuple(range(1235)), lambda i: i // 1234, sign)
    striped = tuple(0 if i < 16 or i % 16 == 0 else i for i in range(4096))
    check(striped, box, sign)
    check(tuple(range(len(striped))), striped.__getitem__, sign)
    check((1, 2) * 32 + tuple(range(9000)), box, sign)
    check(tuple(range(6000)) + (3, 4, 5) * 700, str, str.upper)
    check((b"", b"set", b"SET", b"lamp", b"LAMP") * 800, bytes.lower, len)
    check((-1, -2, 2**290, -(2**290)) * 200, abs, lambda x: (x, x % 3))
    check(tuple(range(900)), lambda i: (-1, -2)[i % 2], str)
    print("Two-stage table checks passed")


if __name__ == "__main__":
    main()

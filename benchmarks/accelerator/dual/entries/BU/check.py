"""Check the two stages against direct ordered evaluation."""

from candidate import run


def identity(value):
    return value


def minute(seconds):
    return seconds // 60


def label(value):
    return f"{value // 60}h {value % 60:02d}m"


def check(prepare, finish, items):
    expected = tuple(finish(prepare(item)) for item in items)
    actual = run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, want in zip(actual, expected):
        assert type(got) is type(want)
        assert got == want


def forbidden(*args):
    raise AssertionError("inspected a protected value")


class DifficultType(type):
    __hash__ = __eq__ = __ne__ = __bool__ = forbidden


class Opaque(metaclass=DifficultType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __lt__ = forbidden
    __str__ = __repr__ = __int__ = __bytes__ = forbidden


class Number(int, metaclass=DifficultType):
    __hash__ = __eq__ = __ne__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=DifficultType):
    __hash__ = __eq__ = __ne__ = __bool__ = __str__ = forbidden


class Octets(bytes, metaclass=DifficultType):
    __hash__ = __eq__ = __ne__ = __bool__ = __bytes__ = forbidden


def difficult_values():
    # No index may be used for either stage of these identity conversions.
    data = (Opaque(), Number(1), Text("a"), Octets(b"a"), True, 1.0, (1,), None)
    calls = []

    def prepare(x):
        calls.append("prepare")
        return x

    def finish(x):
        calls.append("finish")
        return x

    items = data * 9
    got = run(prepare, finish, items)
    assert type(got) is tuple and len(got) == len(items)
    assert all(x is y for x, y in zip(got, items))
    assert calls == ["prepare", "finish"] * len(items)

    # Change the exact type at each stage, including matching text and bytes.
    mixed = data + (1, "a", b"a", 0, False, b"", "", -1, -2)
    for raw, convert in ((mixed * 19, identity),
                         (tuple(range(325)), lambda i: mixed[i % len(mixed)])):
        got = run(convert, identity, raw)
        assert type(got) is tuple and len(got) == len(raw)
        for result, source in zip(got, raw):
            value = convert(source)
            assert type(result) is type(value)
            if type(value) is int or type(value) is str or type(value) is bytes:
                assert result == value
            else:
                assert result is value

    # Final answers can be unhashable, hostile to comparison, or falsey.
    outputs = (Opaque(), None, False, 0, 0.0, "", b"")
    for keys in ((0, 1, 2, 3, 4, 5, 6) * 16, tuple(range(300))):
        values = run(lambda x: x % 7, outputs.__getitem__, keys)
        assert len(values) == len(keys)
        assert all(v is outputs[x % 7] for v, x in zip(values, keys))


def check_failure(size, bad, in_prepare, failure):
    log = []

    def prepare(x):
        log.append(("prepare", x))
        if in_prepare and x == bad:
            raise failure
        return x + 10

    def finish(y):
        log.append(("finish", y))
        if not in_prepare and y == bad + 10:
            raise failure
        return -y

    try:
        run(prepare, finish, tuple(range(size)))
    except Exception as error:
        if type(failure) is StopIteration:
            assert type(error) is RuntimeError and error.__cause__ is failure
        else:
            assert error is failure
    else:
        raise AssertionError("lost a callback failure")

    expected = []
    for x in range(bad):
        expected.extend((("prepare", x), ("finish", x + 10)))
    expected.append(("prepare", bad))
    if not in_prepare:
        expected.append(("finish", bad + 10))
    assert log == expected


def test_order_and_reuse():
    log = []

    def prepare(x):
        log.append(("prepare", x))
        return x // 10

    def finish(value):
        log.append(("finish", value))
        return value + 1

    batch = (10, 11, 20, 10) * 10
    expected = [("prepare", 10), ("finish", 1), ("prepare", 11),
                ("prepare", 20), ("finish", 2)]
    assert run(prepare, finish, batch) == (2, 2, 3, 2) * 10
    assert log == expected
    log.clear()
    assert run(prepare, finish, batch) == (2, 2, 3, 2) * 10
    assert log == expected


def main():
    assert run(minute, label, (3661, 3718, 3720, 0, 3661)) == (
        "1h 01m", "1h 01m", "1h 02m", "0h 00m", "1h 01m"
    )
    for size in (0, 1, 15, 16, 31, 32, 33, 2047, 2048, 2049, 4096, 4097, 12503):
        unique = tuple(range(size))
        check(identity, label, unique)
        check(minute, label, unique)
        check(minute, label, tuple(i % 13 for i in unique))

    # Force several turnovers in both indexes while alternating key types.
    numbers = tuple(i - (i % 5 == 1) for i in range(13511))
    mixed = tuple((i, str(i), str(i).encode("ascii"))[i % 3] for i in numbers)
    check(identity, identity, mixed)
    check(identity, identity, mixed[::-1])
    # An input hit can still refer to a completed position after the
    # intermediate index alone has run out of room.
    check(identity, label, tuple(range(4096)) + (0, 4096, 1, 0))
    assert hash(-1) == hash(-2)
    check(identity, identity, (-1, -2, 1 << 173, -(1 << 173)) * 55)
    check(lambda x: -1 - x % 2, identity, tuple(range(500)))
    difficult_values()
    test_order_and_reuse()
    for size, bad in ((1, 0), (9, 3), (93, 66), (4100, 4096)):
        for stage in (False, True):
            for error in (StopIteration(), KeyError("missing"), ValueError("invalid")):
                check_failure(size, bad, stage, error)
    print("Ordered two-stage checks passed")


if __name__ == "__main__":
    main()

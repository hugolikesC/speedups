"""Deterministic checks for an ordered first-batch map."""

import candidate


def forbid(*args):
    raise AssertionError("unexpected comparison, hash or inspection")


class HostileMeta(type):
    __eq__ = __ne__ = __hash__ = forbid


class Hostile(metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __hash__ = forbid
    __bool__ = __repr__ = forbid


class IntChild(int, metaclass=HostileMeta):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


class TextChild(str):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


class BytesChild(bytes):
    __eq__ = __ne__ = __lt__ = __hash__ = forbid


def fallback(items):
    seen = []

    def record(value):
        seen.append(value)
        return False

    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(items) == len(seen)
    assert all(output is False for output in result)
    assert all(actual is wanted for actual, wanted in zip(seen, items))


def conversion(value):
    if type(value) is int:
        return (None, False, 0, True, 1, -value)[value % 6]
    return value[::-1]


def compare(items):
    seen = []

    def record(value):
        seen.append(value)
        return conversion(value)

    expected = tuple(map(conversion, items))
    result = candidate.run(record, items)
    assert type(result) is tuple and len(result) == len(expected)
    assert all(type(x) is type(y) and x == y for x, y in zip(result, expected))
    assert tuple(dict.fromkeys(seen)) == tuple(dict.fromkeys(items))
    # Every call corresponds to a separate occurrence in input order.
    stream = iter(items)
    assert all(value in stream for value in seen)
    return seen


def errors(items, target):
    for failure in (StopIteration("short"), KeyError("key"), ValueError("value")):
        calls = []

        def convert(value):
            calls.append(value)
            if value == target:
                raise failure
            return value

        try:
            candidate.run(convert, items)
        except Exception as error:
            if type(failure) is StopIteration:
                assert type(error) is RuntimeError
            else:
                assert error is failure
        else:
            raise AssertionError("a callback error was swallowed")
        assert calls[-1] == target and calls.count(target) == 1


def main():
    assert candidate.run(abs, (-3, 0, 2, -3)) == (3, 0, 2, 3)
    assert candidate.run(abs, ()) == ()
    assert candidate.run(conversion, (0, 1, 2) * 20) == (None, False, 0) * 20
    compare((1, 2, 1, 3))
    for size in (15, 16, 31, 32, 33, 2047, 2048, 2049, 4097, 8193):
        compare(tuple(i % 37 for i in range(size)))
    compare((-1, -2, 0, 1 << 250, -(1 << 250)) * 600)
    collisions = (-1, -2) * 1300
    assert candidate.run(lambda x: x, collisions) == collisions
    compare(("wide", "narrow", "", "wide", "café") * 2000)
    compare((b"", b"gloss", b"matte", b"\xff") * 2500)

    distinct = tuple(range(10000, 20240))
    hot = tuple(i % 113 for i in range(10240))
    compare(distinct)
    compare(distinct + hot)
    compare(hot + distinct)
    compare(distinct + hot + distinct)
    compare((8,) * 2048 + tuple(range(2048)) + (7,) * 2048 + (8,))
    # A duplicate-free probe can miss an isolated repeated pair.
    compare((0, 0) + distinct[2:2048])
    first = (10,) * 4097
    assert compare(first) == [10]
    assert compare(first) == [10]
    assert candidate.run(lambda x: x + 1, first) == (11,) * len(first)
    assert candidate.run(lambda x: x - 1, first) == (9,) * len(first)

    bad = Hostile()
    for value in (bad, IntChild(3), TextChild("x"), BytesChild(b"x"), True,
                  False, 0.5, float("nan"), 2 + 0j, {}, [], (bad,)):
        fallback((value,) * 32)
        fallback((1,) * 9000 + (value,))
    fallback((1, True, 1.0) * 256)
    fallback(("letter", b"letter") * 50)
    fallback((bad, b"a", {}, []) * 40)

    errors((1,), 1)
    errors((1, 2, False) * 15, 2)
    errors(distinct, distinct[-1])
    errors(distinct + hot, distinct[132])
    errors(hot + distinct, distinct[32])
    errors(hot, 112)
    errors((3,) * 2048 + (3, 5) * 1024, 5)


if __name__ == "__main__":
    main()

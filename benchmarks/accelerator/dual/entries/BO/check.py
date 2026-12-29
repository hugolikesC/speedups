"""Exact results, stage order, unsafe keys and collisions."""

import candidate


def identity(x):
    return x


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b
    return actual


def examples():
    def label(shelf):
        return f"Shelf {shelf:02d}"

    records = (2413, 2478, 508, 2413, 509)
    assert check(lambda x: x // 100, label, records) == (
        "Shelf 24", "Shelf 24", "Shelf 05", "Shelf 24", "Shelf 05"
    )
    assert check(identity, identity, ()) == ()
    assert check(identity, identity, (None,)) == (None,)
    assert check(identity, label, (3,)) == ("Shelf 03",)


def streams():
    distinct = tuple(range(9301))
    check(lambda x: x - 6100, lambda x: x * 7, distinct)
    check(lambda x: x % 4096, lambda x: -x, distinct)
    check(lambda x: x % 4097, lambda x: x + 3, distinct)
    check(lambda x: str(x % 311), str.upper, distinct)
    check(lambda x: bytes((x % 193,)), bytes.hex, distinct)
    check(lambda x: x // 47, lambda y: (False, 0, None)[y % 3], distinct)

    # Separate probes of input reuse and reuse after a unique input.
    for _ in range(2):
        first, second = [], []

        def prepare(x):
            first.append(x)
            return x % 37

        def finish(y):
            second.append(y)
            return y * 10

        reply = candidate.run(prepare, finish, distinct)
        assert reply == tuple((x % 37) * 10 for x in distinct)
        assert first == list(distinct) and second == list(range(37))
        first.clear()
        second.clear()
        period = tuple(range(19))
        repeated = period * 500
        assert candidate.run(prepare, finish, repeated) == tuple(10 * x for x in repeated)
        assert first == second == list(period)

    assert hash(-1) == hash(-2)
    cycle = (-1, -2, -2, -1, 0, 4096, 8192, 1 << 173, -(1 << 171))
    check(identity, lambda x: x * 2, cycle * 1200)
    check(lambda x: cycle[x % len(cycle)], identity, distinct)
    bursts = (3,) * 73 + (8, 7) * 119 + distinct + (9, 1, 0) * 1531 + (9,) * 500
    check(lambda x: x % 17, lambda x: x * 2, bursts)


def tails():
    # Check every short binary sequence, including an ambiguous early repeat.
    for length in range(2, 9):
        for pattern in range(1 << length):
            seq = tuple(-1 - ((pattern >> i) & 1) for i in range(length))
            check(identity, lambda x: x + 2, seq)
    for length in (1, 7, 1023, 1024, 1025, 2049):
        period = tuple(range(20, 20 + length))
        records = (3, 7, 17) + period * 4 + period[:length // 2]
        check(identity, lambda x: x * 3, records)
        check(identity, lambda x: x * 3, records[:-1] + (0,))


def forbidden(*args):
    raise AssertionError("inspected a protected value")


class TrickyMeta(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=TrickyMeta):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __str__ = __repr__ = __bool__ = forbidden


class Number(int):
    __eq__ = __ne__ = __hash__ = __int__ = __bool__ = forbidden


class Text(str):
    __eq__ = __ne__ = __hash__ = __str__ = __bool__ = forbidden


class Data(bytes):
    __eq__ = __ne__ = __hash__ = __bytes__ = __bool__ = forbidden


def mixed():
    other = (True, 1.0, Number(1), Text("1"), Data(b"1"), Opaque(), None, (Opaque(),))
    keys = (1, "1", b"1", *other, 0, False, 0.0, b"", "") * 145
    check(identity, identity, (0, 1, False, True, 0.0, 1.0, "1", b"1", b"", "") * 101)

    def distinguish(x):
        for i, t in enumerate((int, bool, float, str, bytes, Number, Text, Data, Opaque,
                               type(None), tuple)):
            if type(x) is t:
                return i
        raise AssertionError("unexpected type")

    check(identity, distinguish, keys)
    check(lambda i: keys[i % len(keys)], distinguish, tuple(range(5300)))
    check(identity, distinguish, (b"a",) * 2060 + ("a",))
    check(identity, distinguish, ("a",) * 2060 + (Text("a"),))
    check(identity, distinguish, (1,) * 2060 + (True, Opaque()))
    check(identity, distinguish, (Opaque(),) + (1, 2) * 2060)
    assert all(type(x) is Opaque for x in candidate.run(identity, lambda x: Opaque(), keys))

    events = []

    def first(x):
        events.append(1)
        return x

    def second(x):
        events.append(2)
        return None

    assert candidate.run(first, second, other * 4) == (None,) * (len(other) * 4)
    assert events == [1, 2] * (len(other) * 4)


def errors():
    for items in ((2,), (1, 2, 3), (1,) * 2060 + (2, 3)):
        for stage in ("prepare", "finish"):
            for error in (StopIteration, KeyError, TypeError, ValueError):
                events = []
                failure = error("stop here")

                def call(name, x):
                    events.append((name, x))
                    if x == 2 and stage == name:
                        raise failure
                    return x

                try:
                    candidate.run(lambda x: call("prepare", x), lambda x: call("finish", x), items)
                except Exception as exc:
                    if error is StopIteration:
                        assert type(exc) is RuntimeError and exc.__cause__ is failure
                    else:
                        assert exc is failure
                else:
                    raise AssertionError("lost callback failure")
                expected = [("prepare", 1), ("finish", 1)] if len(items) > 1 else []
                expected.append(("prepare", 2))
                if stage == "finish":
                    expected.append(("finish", 2))
                assert events == expected


if __name__ == "__main__":
    examples()
    streams()
    tails()
    mixed()
    errors()

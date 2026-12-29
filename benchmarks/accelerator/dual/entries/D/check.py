"""Check values, exact types, callback order and rejection of unsafe keys."""

from candidate import run


def cartons(units):
    return (units + 9) // 10


def carton_label(count):
    return f"{count} carton" if count == 1 else f"{count} cartons"


def example():
    assert run(cartons, carton_label, ()) == ()
    assert run(cartons, carton_label, (21,)) == ("3 cartons",)
    assert run(cartons, carton_label, (1, 10, 11, 7, 20, 21)) == (
        "1 carton", "1 carton", "2 cartons", "1 carton", "2 cartons", "3 cartons")
    assert run(cartons, carton_label, (11,) * 9000) == ("2 cartons",) * 9000


def verify(keys):
    # Unique input positions make each preparation observable.
    items = tuple(range(len(keys)))
    prepared = []
    finished = []

    def prepare(i):
        prepared.append(i)
        return keys[i]

    def finish(x):
        finished.append(x)
        return x, type(x)

    answers = run(prepare, finish, items)
    assert type(answers) is tuple and len(answers) == len(keys)
    assert prepared == list(items)
    for received, expected in zip(answers, keys):
        assert type(received) is tuple and type(received[0]) is type(expected)
        assert received[0] == expected and received[1] is type(expected)
    return finished


def traffic():
    distinct = tuple(range(10000))
    assert verify(distinct) == list(distinct)
    assert verify((5,) * 10000) == [5]
    assert verify((-1, -2) * 5000) == [-1, -2]
    assert verify(("red",) * 8 + ("blue",) * 12 + ("red",) * 4) == ["red", "blue"]
    calls = verify((b"a", b"b", b"c") * 1000)
    assert calls[:3] == [b"a", b"b", b"c"] and len(calls) <= 4
    phases = ("a", "b", "a") + (15,) * 3000 + (b"15",) * 3000 + ("15",) * 3000
    assert len(verify(phases)) == 5
    for period in (3, 16, 17, 127, 512, 1024):
        keys = tuple(i % period for i in range(10000))
        assert len(verify(keys)) < len(keys) // 2
    cycle = tuple(range(7)) * 900
    verify(distinct + cycle + distinct)
    verify(cycle + distinct + cycle)
    # Fill the table, hit it at capacity, then require a new key.
    verify((0, 1, 0) + tuple(range(2, 4096)) + (1, 4096, 4097, 4096) + cycle)
    verify((2**300, -2**300, 0, -1, -2) * 1400)


def forbidden(*args):
    raise AssertionError("a protected operation ran")


class StrictType(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=StrictType):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __repr__ = __str__ = __bool__ = forbidden
    __getattribute__ = forbidden


class SpecialInt(int, metaclass=StrictType):
    __eq__ = __ne__ = __hash__ = forbidden


class SpecialText(str):
    __eq__ = __ne__ = __hash__ = forbidden


class SpecialBytes(bytes):
    __eq__ = __ne__ = __hash__ = forbidden


def mixed():
    value = Opaque()
    items = (1, True, 1.0, SpecialInt(1), "1", b"1", value, SpecialText("1"),
             SpecialBytes(b"1"), False, 0, None, 1)
    for prefix in ((), ("a", "b", "a"), (b"x", b"y", b"x"), (value,)):
        stream = prefix + items * 70
        result = run(lambda x: x, type, stream)
        assert len(result) == len(stream)
        assert all(got is type(x) for got, x in zip(result, stream))

    # The same opaque intermediate must be passed through every time.
    visits = []

    def touch(x):
        visits.append(type(x))
        return value

    result = run(touch, touch, (value,) * 80)
    assert len(visits) == 160 and all(type(x) is Opaque for x in result)
    keys = (1, 2, 1, 3, 4, 3) * 30
    outcomes = (None, False, 0, value)
    result = run(lambda x: x, lambda x: outcomes[x - 1], keys)
    assert all(type(y) is type(outcomes[x - 1]) for x, y in zip(keys, result))
    assert run(lambda x: x, lambda x: 17, keys) == (17,) * len(keys)


def errors(stage, error):
    events = []

    def prepare(i):
        events.append(("p", i))
        if stage == "p" and i == 3:
            raise error
        return (8, 9, 8, 10, 11)[i]

    def finish(x):
        events.append(("f", x))
        if stage == "f" and x == 10:
            raise error
        return x + 1

    try:
        run(prepare, finish, (0, 1, 2, 3, 4))
    except Exception as caught:
        if isinstance(error, StopIteration):
            assert type(caught) is RuntimeError and caught.__cause__ is error
        else:
            assert caught is error
    else:
        raise AssertionError("missing callback failure")
    expected = [("p", 0), ("f", 8), ("p", 1), ("f", 9), ("p", 2), ("p", 3)]
    if stage == "f":
        expected.append(("f", 10))
    assert events == expected


if __name__ == "__main__":
    example()
    traffic()
    mixed()
    for stage in ("p", "f"):
        for error in (StopIteration("end"), KeyError("unknown"), ValueError("bad")):
            errors(stage, error)
    print("OK - exact answers, reuse, transitions, mixed types and error order")

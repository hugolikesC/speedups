"""Independent answer, call-order, and value-boundary checks."""

import candidate


def same(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    same(candidate.run(prepare, finish, items), expected)


def identity(value):
    return value


def example():
    def pieces(line):
        return int(line.partition("/")[2])

    def boxes(count):
        return (count + 11) // 12

    orders = ("A/13", "B/0", "C/12", "D/25", "E/13")
    same(candidate.run(pieces, boxes, orders), (2, 0, 1, 3, 2))
    same(candidate.run(pieces, boxes, ()), ())
    same(candidate.run(pieces, boxes, ("F/37",)), (4,))
    lines = tuple(f"order-{i}/{i % 5}" for i in range(301))
    check(pieces, boxes, lines)


def traffic():
    def format_key(x):
        return ("rack", x // 8, x % 8)

    unique = tuple(range(18000))
    check(identity, format_key, unique)
    check(identity, format_key, (0, 7, 5, 8) * 2600)
    check(identity, format_key, unique[:400] * 10)
    check(lambda x: x % 9, format_key, unique[:800])
    assert hash(-1) == hash(-2)
    check(identity, format_key, (-1, -2, 0, -1, -2) * 127)

    def spread(i):
        if i % 4 == 0:
            return 0
        if i % 4 == 1:
            return str(i)
        if i % 4 == 2:
            return str(i).encode("ascii")
        return i

    # Force a table rollover while the active key type changes.
    check(spread, identity, unique[:7900])
    for n in (1, 2, 15, 16, 17, 31, 32, 63, 64, 65, 127, 257, 4097):
        check(lambda i: i % 2, lambda x: False if x else 0, unique[:n])
        check(lambda i: i if i < n // 2 else i % 3, format_key, unique[:n])
        check(lambda i: i % 3 if i < n // 2 else i, format_key, unique[:n])


def late():
    calls = []

    def prepare(i):
        return str(i) if i < 900 else "late"

    def finish(v):
        calls.append(v)
        return v.upper()

    items = tuple(range(1200))
    same(candidate.run(prepare, finish, items), tuple(prepare(i).upper() for i in items))
    assert "late" in calls and calls.count("late") < 300
    calls.clear()
    same(candidate.run(prepare, finish, items[-40:]), ("LATE",) * 40)
    assert calls == ["late"]


def forbidden(*args):
    raise AssertionError("unsupported object was inspected")


class Guard(type):
    __eq__ = __hash__ = forbidden


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __lt__ = __bool__ = __str__ = __repr__ = forbidden


class Number(int):
    __eq__ = __hash__ = __bool__ = __int__ = forbidden


class Text(str):
    __eq__ = __hash__ = __bool__ = __str__ = forbidden


class Blob(bytes):
    __eq__ = __hash__ = __bool__ = __bytes__ = forbidden


def boundaries():
    obj = Opaque()
    pattern = (0, False, 0.0, Number(0), "a", b"a", Text("a"), Blob(b"a"),
               obj, None, True, 1, (obj,), "", b"")

    def identify(value):
        t = type(value)
        if t is int or t is str or t is bytes or t is bool or t is float:
            return value
        if t is Number:
            return "number subclass"
        if t is Text:
            return "text subclass"
        if t is Blob:
            return "byte subclass"
        return None

    items = pattern * 35
    check(identity, identify, items)
    check(lambda i: pattern[i % len(pattern)], identify, tuple(range(465)))
    check(identify, identity, items)
    outputs = (None, False, 0, "", b"", ())
    check(identity, lambda x: outputs[x], tuple(range(len(outputs))) * 80)
    opaque = candidate.run(identity, lambda x: obj, (1, 2, 1, 2) * 50)
    assert type(opaque) is tuple and len(opaque) == 200
    assert all(type(v) is Opaque for v in opaque)


def failure(stage, exception, n, bad):
    trace = []

    def prepare(i):
        trace.append(("prepare", i))
        if stage == "prepare" and i == bad:
            raise exception("test")
        return i + 10

    def finish(value):
        i = value - 10
        trace.append(("finish", i))
        if stage == "finish" and i == bad:
            raise exception("test")
        return i

    try:
        candidate.run(prepare, finish, tuple(range(n)))
    except Exception as error:
        assert type(error) is (RuntimeError if exception is StopIteration else exception)
        if exception is not StopIteration:
            assert error.args == ("test",)
    else:
        raise AssertionError("missing callback error")
    expected = [(name, i) for i in range(bad) for name in ("prepare", "finish")]
    expected.append(("prepare", bad))
    if stage == "finish":
        expected.append(("finish", bad))
    assert trace == expected


def failure_after_reuse(exception):
    trace = []

    def prepare(item):
        trace.append(("prepare", item))
        return item // 4

    def finish(value):
        trace.append(("finish", value))
        if value == 4:
            raise exception("first key of next window")
        return None

    try:
        candidate.run(prepare, finish, tuple(range(60)))
    except Exception as error:
        assert type(error) is (RuntimeError if exception is StopIteration else exception)
    else:
        raise AssertionError("miss after reuse swallowed a callback error")
    expected = []
    for i in range(17):
        expected.append(("prepare", i))
        if i % 4 == 0:
            expected.append(("finish", i // 4))
    assert trace == expected


def main():
    example()
    traffic()
    late()
    boundaries()
    for stage in ("prepare", "finish"):
        for error in (KeyError, ValueError, StopIteration):
            for n, bad in ((1, 0), (7, 5), (143, 8), (143, 30), (143, 142)):
                failure(stage, error, n, bad)
    for error in (KeyError, ValueError, StopIteration):
        failure_after_reuse(error)


if __name__ == "__main__":
    main()

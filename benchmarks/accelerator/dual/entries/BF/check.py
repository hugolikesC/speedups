"""Deterministic checks of composition, callback order and type boundaries."""

import candidate


def identity(x):
    return x


def check(prepare, finish, items):
    expected = tuple(finish(prepare(x)) for x in items)
    actual = candidate.run(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def examples():
    def aisle(location):
        return location // 100

    def sign(number):
        return f"Aisle {number:02d}"

    places = (302, 307, 501, 302, 512)
    assert candidate.run(aisle, sign, places) == (
        "Aisle 03", "Aisle 03", "Aisle 05", "Aisle 03", "Aisle 05")
    check(aisle, sign, ())
    check(aisle, sign, (901,))
    check(aisle, sign, (107, 204, 107))
    check(aisle, sign, (130,) * 100)
    check(aisle, sign, (101,) + (251, 251, 450, 450) * 20)
    assert candidate.run(identity, str, (302,) * 8) == ("302",) * 8


def reuse():
    calls = []

    def prepare(x):
        calls.append(x)
        return x % 13

    period = tuple(range(257))
    items = period * 34 + period[:101]
    assert candidate.run(prepare, str, items) == tuple(str(x % 13) for x in items)
    assert tuple(calls) == period
    check(identity, str, items[:-1] + (-50,))
    check(identity, str, tuple(range(4096)) * 2)
    check(identity, str, tuple(range(4097)) * 2)
    check(identity, str, (8,) * 4096 + (2,) * 4096 + (9,))

    def finish(x):
        calls.append(x)
        return bytes((x,))

    calls.clear()
    unique = tuple(range(9001))
    reply = candidate.run(lambda x: x % 31, finish, unique)
    assert reply == tuple(bytes((x % 31,)) for x in unique)
    assert calls == list(range(31))
    check(identity, str, unique)
    check(lambda x: x % 4097, str, unique)
    check(lambda x: x // 32, str, unique)
    assert hash(-1) == hash(-2)
    check(identity, str, (-1, -2, -1, 0, -2, -1, 4))
    check(lambda x: -1 - (x % 2), lambda x: x == -2, tuple(range(60)))
    check(identity, bytes.upper, (b"x", b"a", b"B") * 37)
    check(identity, str.lower, ("X", "Y", "X", "Z") * 14)


def trap(*args, **kwargs):
    raise AssertionError("unexpected operation on an ineligible object")


class Guard(type):
    __eq__ = __ne__ = __hash__ = trap


class Wrapped(int, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = __repr__ = trap


class Text(str, metaclass=Guard):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = __repr__ = trap


class Opaque(metaclass=Guard):
    __slots__ = ()
    __hash__ = None
    __eq__ = __ne__ = __bool__ = __repr__ = __getattribute__ = trap


def mixed():
    from itertools import product

    def describe(x):
        if type(x) is int:
            return x
        if type(x) is bool:
            return False
        if type(x) is float:
            return None
        if type(x) is bytes:
            return b"b"
        if type(x) is str:
            return "s"
        return "wrapped"

    odd = Opaque()
    values = (0, 0.0, False, 0, Wrapped(0), b"x", "x", Text("x"), None, odd)
    check(identity, describe, values * 8)
    for row in product((0, False, "x", b"x", Wrapped(0)), repeat=4):
        check(identity, describe, row)
        check(row.__getitem__, describe, (0, 1, 2, 3))
    for row in product((-1, -2, 0), repeat=6):
        check(identity, str, row)
    check(identity, describe, ("x",) * 4097 + (Text("x"),))
    check(lambda x: values[x % len(values)], describe, tuple(range(85)))
    check(lambda x: x % 3, lambda x: (None, False, 0)[x], tuple(range(90)))
    raw = (b"a", b"b", b"a", b"d", b"a", b"c")
    assert all(type(x) is Opaque for x in candidate.run(identity, lambda _: odd, raw))
    calls = []

    def log(x):
        calls.append(type(x))
        return x

    other = (True, 1.0, odd, Wrapped(1), Text("q"), None) * 7
    candidate.run(log, log, other)
    assert len(calls) == 2 * len(other)
    assert all(t is type(other[i // 2]) for i, t in enumerate(calls))


def failures():
    # Each path has a distinct prefix ending at the operation that fails.
    for items in ((0,), (0, 1), (0,) * 12, (0, 1, 2, 3), (0, 1) * 7, (0, 1, 0, 3)):
        target = items[1] if len(items) > 1 else 0
        for stage in ("prepare", "finish"):
            for exception in (KeyError, StopIteration, ArithmeticError):
                problem = exception("test")
                events = []

                def call(name, x):
                    events.append((name, x))
                    if name == stage and x == target:
                        raise problem
                    return x

                try:
                    candidate.run(lambda x: call("prepare", x),
                                  lambda x: call("finish", x), items)
                except Exception as error:
                    if exception is StopIteration:
                        assert type(error) is RuntimeError and error.__cause__ is problem
                    else:
                        assert error is problem
                else:
                    raise AssertionError("callback failure lost")
                prior = [("prepare", 0), ("finish", 0)] if target else []
                expected = prior + [("prepare", target)]
                if stage == "finish":
                    expected.append(("finish", target))
                assert events == expected

    events = []

    def prepare(x):
        events.append(("read", x))
        return x // 10

    def finish(k):
        events.append(("lookup", k))
        return {2: None}[k]

    try:
        candidate.run(prepare, finish, (20, 21, 50, 30))
    except KeyError as error:
        assert error.args == (5,)
    else:
        raise AssertionError("callback KeyError lost")
    assert events == [("read", 20), ("lookup", 2), ("read", 21),
                      ("read", 50), ("lookup", 5)]


if __name__ == "__main__":
    examples()
    reuse()
    mixed()
    failures()

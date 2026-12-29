"""Check the two-stage evaluator against ordinary left-to-right calls."""

from candidate import run


def direct(prepare, finish, items):
    return tuple(finish(prepare(x)) for x in items)


def compare(prepare, finish, items):
    actual = run(prepare, finish, items)
    expected = direct(prepare, finish, items)
    assert type(actual) is tuple and len(actual) == len(expected)
    for a, b in zip(actual, expected):
        assert type(a) is type(b) and a == b


def identity(x):
    return x


def tray(part):
    return part // 100


def sign(number):
    return f"Tray {number:02d}"


def streams():
    assert run(tray, sign, ()) == ()
    assert run(tray, sign, (312,)) == ("Tray 03",)
    assert run(tray, sign, (1204, 1205, 312, 1299)) == (
        "Tray 12", "Tray 12", "Tray 03", "Tray 12")
    inputs = tuple(range(16000))
    compare(identity, sign, inputs)
    compare(tray, sign, inputs)
    compare(identity, sign, (313,) * 1000)
    compare(lambda x: x // 3 if x < 2000 else x, sign, inputs)
    compare(lambda x: x if x < 2700 else x % 93, sign, inputs)

    # Distinct tickets visit the same tray in different rounds.
    for period in (1, 2, 53, 64, 129, 509, 2049, 4097):
        calls = []

        def render(key):
            calls.append(key)
            return key.upper()

        def route(x):
            return f"aisle {x % period}"

        actual = run(route, render, inputs)
        assert actual == direct(route, str.upper, inputs)
        assert len(calls) < len(inputs)

    def paired(x):
        number = x // 2
        if number % 3 == 0:
            return number
        s = str(number)
        return s if number % 3 == 1 else s.encode()

    # Fill all three tables, then switch to a disjoint range and back.
    compare(paired, identity, inputs + inputs[:100])
    compare(paired, identity, inputs + tuple(range(32000, 32200, 2)) + inputs[:500])
    assert hash(-1) == hash(-2)
    compare(identity, identity, (-1, -2, 1 << 300, -(1 << 500), -1) * 300)
    compare(identity, lambda x: (None, False, 0, b"", "")[x % 5], inputs[:13] * 80)
    assert run(identity, identity, (2,) * 100) == (2,) * 100
    assert run(identity, sign, (2,) * 100) == ("Tray 02",) * 100


def forbidden(*args):
    raise AssertionError("visited an opaque value")


class Meta(type):
    __eq__ = __ne__ = __hash__ = forbidden


class Opaque(metaclass=Meta):
    __slots__ = ()
    __eq__ = __ne__ = __bool__ = __repr__ = __str__ = forbidden
    __hash__ = None


class Hostile(str, metaclass=Meta):
    __eq__ = __ne__ = __bool__ = __hash__ = forbidden


class Number(int, metaclass=Meta):
    __eq__ = __ne__ = __bool__ = __hash__ = forbidden


def mixed():
    opaque = Opaque()
    items = (1, True, 1.0, Number(1), False, 0, b"", "", Hostile(""),
             opaque, -0.0, 0.0, None, b"art", "art") * 100
    unsupported = []

    def finish(value):
        kind = type(value)
        if kind is int or kind is str or kind is bytes:
            return value
        unsupported.append(kind)
        return opaque

    result = run(identity, finish, items)
    expected_types = []
    for source, answer in zip(items, result):
        kind = type(source)
        if kind is int or kind is str or kind is bytes:
            assert type(answer) is kind and answer == source
        else:
            assert type(answer) is Opaque
            expected_types.append(kind)
    assert len(result) == len(items) and len(unsupported) == len(expected_types)
    assert all(t is u for t, u in zip(unsupported, expected_types))
    assert all(type(x) is Opaque for x in run(tray, lambda x: opaque, tuple(range(200))))


def failure(n, bad, stage, error):
    events = []

    def invoke(which, x):
        events.append((which, x))
        if which == stage and x == bad:
            raise error
        return x

    try:
        run(lambda x: invoke(0, x), lambda x: invoke(1, x), tuple(range(n)))
    except Exception as exc:
        if isinstance(error, StopIteration):
            assert type(exc) is RuntimeError
        else:
            assert exc is error
    else:
        raise AssertionError("lost callback error")
    assert events == [(i % 2, i // 2) for i in range(2 * bad + stage + 1)]


if __name__ == "__main__":
    streams()
    mixed()
    for n, bad in ((3, 0), (3, 2), (150, 0), (150, 63), (150, 65), (150, 88),
                   (150, 127), (150, 128), (150, 149), (1200, 1100)):
        for stage in (0, 1):
            for kind in (StopIteration, KeyError, ValueError):
                failure(n, bad, stage, kind("callback failure"))
    print("Ordered two-stage checks passed")

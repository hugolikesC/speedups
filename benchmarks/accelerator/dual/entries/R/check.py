"""Order, isolation, type and failure checks for the two-stage map."""

from candidate import run


def verify(actual, expected):
    assert type(actual) is tuple and len(actual) == len(expected)
    for got, wanted in zip(actual, expected):
        assert type(got) is type(wanted) and got == wanted


def test_hours():
    def hour(minutes):
        return minutes // 60

    def display(number):
        return f"{number:02d}:00"

    verify(run(hour, display, ()), ())
    verify(run(hour, display, (77,)), ("01:00",))
    times = (0, 5, 60, 95, 119, 1439)
    verify(run(hour, display, times),
           ("00:00", "00:00", "01:00", "01:00", "01:00", "23:00"))


def test_order_and_isolation():
    events = []

    def prepare(x):
        events.append(("p", x))
        return x // 10

    def finish(y):
        events.append(("f", y))
        return y * 100

    for _ in range(2):
        events.clear()
        verify(run(prepare, finish, (17, 18, 17, 20, 21, 18, 30)),
               (100, 100, 100, 200, 200, 100, 300))
        assert events == [("p", 17), ("f", 1), ("p", 18), ("p", 20),
                          ("f", 2), ("p", 21), ("p", 30), ("f", 3)]


def test_streams():
    fresh = tuple(range(10000))
    pairs = tuple(i // 2 for i in fresh)
    verify(run(str, str.upper, fresh), tuple(map(str, fresh)))
    expected = tuple(map(str, pairs))
    # Both of these streams cross a table capacity boundary.
    preparations = []
    finishes = []

    def prepare(x):
        preparations.append(x)
        return x

    def finish(y):
        finishes.append(y)
        return str(y)

    verify(run(prepare, finish, pairs), expected)
    assert preparations == finishes == list(range(5000))
    finishes.clear()
    verify(run(lambda i: i // 2, finish, fresh), expected)
    assert finishes == list(range(5000))

    def mixed(i):
        number, kind = divmod(i // 2, 3)
        if kind == 0:
            return number
        if kind == 1:
            return str(number)
        return str(number).encode("ascii")

    # The combined capacity also applies when no single type fills a table.
    verify(run(mixed, lambda x: x, fresh), tuple(map(mixed, fresh)))

    for order in (fresh, fresh[::-1]):
        finishes.clear()
        result = run(lambda i: i if i < 5000 else i % 7, finish, order)
        verify(result, tuple(str(i if i < 5000 else i % 7) for i in order))
        assert len(finishes) < len(order)


def forbidden(*args):
    raise AssertionError("user object inspected")


class OpaqueType(type):
    __eq__ = __ne__ = __hash__ = __bool__ = forbidden


class Opaque(metaclass=OpaqueType):
    __slots__ = ()
    __eq__ = __ne__ = __hash__ = __lt__ = __bool__ = __str__ = __repr__ = forbidden


class Unhashable(Opaque):
    __slots__ = ()
    __hash__ = None


class Number(int, metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __bool__ = __int__ = forbidden


class Text(str, metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __bool__ = __str__ = forbidden


class Binary(bytes, metaclass=OpaqueType):
    __eq__ = __ne__ = __hash__ = __bool__ = __bytes__ = forbidden


def test_types():
    # Plain -1 and -2 have the same CPython hash. Text and bytes must stay apart.
    pattern = (-1, -2, 0, 1, True, 1.0, "same", b"same", Opaque(),
               Unhashable(), Number(1), Text("same"), Binary(b"same"))
    expected = (-1, -2, 0, 1, "bool", b"float", None, False,
                "opaque", "opaque", "opaque", "opaque", "opaque")
    kinds = []

    def describe(x):
        kind = type(x)
        kinds.append(kind)
        if kind is int:
            return x
        if kind is bool:
            return "bool"
        if kind is float:
            return b"float"
        if kind is str:
            return None
        if kind is bytes:
            return False
        return "opaque"

    items = pattern * 100
    verify(run(lambda x: x, describe, items), expected * 100)
    kinds.clear()
    verify(run(lambda i: items[i], describe, tuple(range(len(items)))), expected * 100)
    for kind in (bool, float, Opaque, Unhashable, Number, Text, Binary):
        assert sum(t is kind for t in kinds) == 100
    assert sum(t is int for t in kinds) == 4
    assert sum(t is str or t is bytes for t in kinds) == 2

    answer = Unhashable()
    result = run(lambda i: i % 3, lambda x: answer, tuple(range(500)))
    assert len(result) == 500 and all(type(x) is Unhashable for x in result)


def test_errors():
    # Cover tiny, indexed, skipped and final positions in all-distinct streams.
    for size, at in ((1, 0), (3, 1), (17, 8), (400, 77), (400, 128), (400, 399)):
        for stage in (0, 1):
            for problem in (KeyError("absent"), ValueError("bad"), StopIteration("end")):
                trace = []

                def visit(x, which):
                    trace.append((x, which))
                    if x == at and which == stage:
                        raise problem
                    return x

                try:
                    run(lambda x: visit(x, 0), lambda y: visit(y, 1), tuple(range(size)))
                except Exception as caught:
                    if type(problem) is StopIteration:
                        assert type(caught) is RuntimeError
                    else:
                        assert caught is problem
                else:
                    raise AssertionError("callback failure lost")
                assert trace == [divmod(i, 2) for i in range(2 * at + stage + 1)]


if __name__ == "__main__":
    test_hours()
    test_order_and_isolation()
    test_streams()
    test_types()
    test_errors()
    print("Two-stage checks passed.")
